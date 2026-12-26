"""resign.py TREE OUT KEYS LIST: signs with our key every APK that carries the platform key of framework-res.apk, puts our certificate into
plat_mac_permissions.xml, and appends all of them to LIST. APKs that LIST already replaces or deletes are left out."""
import os, re, subprocess, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
tree, out, keys, lst = sys.argv[1:]
run = lambda *a: subprocess.run(a, capture_output=True, text=True)
def cert(p):
    r = run('apksigner', 'verify', '--print-certs', '--min-sdk-version', '30', p).stdout
    m = re.search(r'certificate SHA-256 digest: ([0-9a-f]{64})', r); return m and m[1]
done = [l.split('\t') for l in open(lst).read().splitlines()]
skip = lambda p: any(p == l[0] or (l[1] == 'DELETE' and p.startswith(l[0] + '/')) for l in done)
apks = sorted(os.path.join(d, f)[len(tree):] for d, _, fs in os.walk(tree) for f in fs if f.endswith('.apk') and not os.path.islink(os.path.join(d, f)))
with ThreadPoolExecutor(8) as ex: certs = dict(zip(apks, ex.map(lambda p: cert(tree + p), apks)))
old = certs['/system/framework/framework-res.apk']; assert old
plat = [p for p in apks if certs[p] == old]; todo = [p for p in plat if not skip(p)]
new = subprocess.run(['openssl', 'x509', '-in', keys + '/platform.x509.pem', '-outform', 'DER'], capture_output=True, check=True).stdout.hex()
content = lambda p: {(i.filename, i.CRC, i.file_size, i.compress_type) for i in zipfile.ZipFile(p).infolist() if not i.filename.startswith('META-INF/')}
aligned = lambda p: run('zipalign', '-c', '-p', '4', p).returncode
def one(p):
    s, d = tree + p, out + p; os.makedirs(os.path.dirname(d), exist_ok=True)
    r = run('apksigner', 'sign', '--key', keys + '/platform.pk8', '--cert', keys + '/platform.x509.pem', '--v1-signing-enabled', 'false', '--v2-signing-enabled', 'true',
            '--v3-signing-enabled', 'true', '--v4-signing-enabled', 'false', '--alignment-preserved', 'true', '--min-sdk-version', '30', '--in', s, '--out', d)
    assert r.returncode == 0, (p, r.stderr[-400:]); assert content(s) == content(d), p; assert aligned(s) == aligned(d), p; return cert(d)
with ThreadPoolExecutor(8) as ex: got = set(ex.map(one, todo))
assert len(got) == 1 and old not in got, got
# the old certificate, as it stands in the policy: found through the APK's own signing block
p = '/system/etc/selinux/plat_mac_permissions.xml'; s = open(tree + p).read(); import hashlib
hit = [x for x in re.findall(r'signature="([0-9a-fA-F]+)"', s) if hashlib.sha256(bytes.fromhex(x)).hexdigest() == old]; assert len(hit) == 1 and s.count(hit[0]) == 1
os.makedirs(os.path.dirname(out + p), exist_ok=True); open(out + p, 'w').write(s.replace(hit[0], new))
open(lst, 'a').write(''.join(f'{q}\t{out}{q}\t=\n' for q in todo + [p]))
print('platform apps', len(plat), 'signed here', len(todo), 'patched or removed', len(plat) - len(todo))
