"""apply.py BASE.img OUT.img LIST WORKDIR: applies a file list to an ext4 image and proves that only those files changed.
LIST lines, tab separated: path, source, mode, group, label. Mode "=" replaces a file and keeps its mode, owner and label.
Source DIR makes a folder; DELETE removes a file or a whole folder. Owner of new files is root."""
import filecmp, os, re, shutil, subprocess, sys, time
base, final, lst, W = sys.argv[1:]; img = W + '/new.img'
run = lambda *a: subprocess.run(a, capture_output=True, text=True)
ask = lambda c, i=base: run('debugfs', '-R', c, i).stdout
exists = lambda p: ask('stat ' + p).startswith('Inode:')
def attrs(p, i):
    s = ask('stat ' + p, i)
    return (re.search(r'Mode:\s+0?(\d{3,4})\b', s)[1][-3:], int(re.search(r'User:\s+(\d+)', s)[1]), int(re.search(r'Group:\s+(\d+)', s)[1]),
            re.search(r'security\.selinux \(\d+\) = "([^"\\]+)', s)[1])
shutil.rmtree(W, True); os.makedirs(W); subprocess.check_call(['cp', '--sparse=always', base, img])
now = int(time.time())   # real dates: Android keeps parsed packages while the file or its folder looks older than its cache
cmds, spec, gone = [], {}, []
def remove(p):
    s = ask('stat ' + p); assert s.startswith('Inode:'), ('missing', p)
    if 'Type: directory' not in s: cmds.append('rm ' + p); gone.append(p); return
    for l in ask('ls -p ' + p).split('\n'):
        n = l.split('/')
        if len(n) > 5 and n[5] not in ('.', '..'): remove(p + '/' + n[5])
    cmds.append('rmdir ' + p)
for n, line in enumerate(open(lst).read().splitlines()):
    p, src, mode, gid, label = (line.split('\t') + ['', '', ''])[:5]
    if src == 'DELETE': remove(p); continue
    folder = src == 'DIR'; old = exists(p); assert p not in spec, ('twice', p)
    assert folder or os.path.getsize(src), ('empty', src); assert old == (mode == '='), ('exists' if old else 'missing', p)
    m, u, g, lab = attrs(p, base) if old else (mode, 0, int(gid), label)
    if old: cmds.append('rm ' + p)
    spec[p] = (src, (m, u, g, lab)); open(f'{W}/label{n}', 'wb').write(lab.encode() + b'\0')
    cmds += [f'mkdir {p}' if folder else f'write {src} {p}', f'sif {p} mode {"040" if folder else "0100"}{m}', f'sif {p} uid {u}', f'sif {p} gid {g}']
    cmds += [f'sif {q} {t} @{now}' for q in ((p, os.path.dirname(p)) if p.endswith('.apk') else (p,)) for t in ('mtime', 'atime', 'ctime', 'crtime')]
    cmds.append(f'ea_set -f {W}/label{n} {p} security.selinux')
open(W + '/commands', 'w').write('\n'.join(cmds) + '\n')
r = run('debugfs', '-w', '-f', W + '/commands', img); log = r.stdout + r.stderr
assert not re.search(r'error|not found|no space|fail|invalid', re.sub(r'(?m)^debugfs: .*$', '', log), re.I), log[-1500:]
assert run('e2fsck', '-fy', img).returncode <= 1; r = run('e2fsck', '-fn', img); assert r.returncode == 0, r.stdout; print(r.stdout.strip().split('\n')[-1])
for d, i in (('a', base), ('b', img)): os.makedirs(f'{W}/{d}'); run('debugfs', '-R', f'rdump / {W}/{d}', i)
walk = lambda r: {os.path.join(d, f)[len(r):] for d, _, fs in os.walk(r) for f in fs}
a, b = walk(W + '/a'), walk(W + '/b'); files = {p for p in spec if spec[p][0] != 'DIR'}; assert len(a) > 1000, 'base image not read'
changed = {p for p in a & b if not os.path.islink(W + '/a' + p) and not filecmp.cmp(W + '/a' + p, W + '/b' + p, False)}
assert a - b == set(gone), (a - b) ^ set(gone); assert (b - a) | changed == files, ((b - a) | changed) ^ files
for p, (src, want) in spec.items():
    assert attrs(p, img) == want, (p, attrs(p, img), want); assert src == 'DIR' or filecmp.cmp(src, W + '/b' + p, False), p
print('changed', len(changed), 'added', len(b - a), 'removed', len(gone), '- exactly the listed files; content, mode, owner and label correct')
shutil.copyfile(img, final + '.part'); assert filecmp.cmp(img, final + '.part', False), 'copy differs'; os.replace(final + '.part', final); shutil.rmtree(W)
