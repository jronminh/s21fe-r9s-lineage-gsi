"""Small APK edits with fixed dates.
apk.py add APK FILE...                 append files at the top level
apk.py replace IN OUT NAME=FILE...     copy without the old signature, replacing or adding entries"""
import os, sys, zipfile
DATE = (2009, 1, 1, 0, 0, 0)
cmd, *a = sys.argv[1:]
if cmd == 'add':
    with zipfile.ZipFile(a[0], 'a') as z:
        for f in sorted(a[1:]): z.writestr(zipfile.ZipInfo(os.path.basename(f), DATE), open(f, 'rb').read(), zipfile.ZIP_DEFLATED)
elif cmd == 'replace':
    src, dst, *pairs = a; new = dict(p.split('=', 1) for p in pairs); z = zipfile.ZipFile(src); dex = z.getinfo('classes.dex').compress_type
    with zipfile.ZipFile(dst, 'w') as o:
        for i in z.infolist():
            if i.filename.startswith('META-INF/') and i.filename.rsplit('.', 1)[-1] in ('RSA', 'SF', 'MF', 'EC'): continue
            n = zipfile.ZipInfo(i.filename, DATE); n.compress_type = i.compress_type
            o.writestr(n, open(new.pop(i.filename), 'rb').read() if i.filename in new else z.read(i.filename))
        for name, f in new.items():
            n = zipfile.ZipInfo(name, DATE); n.compress_type = dex; o.writestr(n, open(f, 'rb').read())
else: sys.exit(__doc__)
