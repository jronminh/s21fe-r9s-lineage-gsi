"""In <overlay>, turn android:isGame into isStatic and android:versionCode into priority (private attributes aapt will not write)."""
import zipfile,struct,sys
src,dst=sys.argv[1:]; z=zipfile.ZipFile(src); b=z.read('AndroidManifest.xml'); assert struct.unpack_from('<HH',b,0)==(3,8)
o=8; t,hs,sz,n,ns,fl,ss,_=struct.unpack_from('<HHIIIIII',b,o); assert ns==0; S=[]
for i in range(n):
    p=o+ss+struct.unpack_from('<I',b,o+hs+4*i)[0]
    if fl&256: l=b[p+1]; S.append(b[p+2:p+2+l].decode())
    else: l=struct.unpack_from('<H',b,p)[0]; S.append(b[p+2:p+2+2*l].decode('utf-16le'))
e=o+sz; t2,h2,s2=struct.unpack_from('<HHI',b,e); assert t2==0x180; ids=list(struct.unpack_from('<%dI'%((s2-8)//4),b,e+8)); body=bytearray(b[e+s2:])
k=len(ids); S2=S[:k]+['isStatic','priority']+S[k:]; ids2=ids+[0x0101055a,0x0101001c]; mp=lambda x:x if x==0xffffffff or x<k else x+2; q=0; done=0
g=lambda a:struct.unpack_from('<I',body,a)[0]
def w(a): struct.pack_into('<I',body,a,mp(g(a)))
while q<len(body):
    ty,h,s=struct.unpack_from('<HHI',body,q); w(q+12); w(q+16); w(q+20)
    if ty==0x102:
        ast,asz,ac=struct.unpack_from('<HHH',body,q+24); at=[]
        for i in range(ac):
            a=q+16+ast+asz*i; w(a);w(a+4);w(a+8)
            if body[a+15]==3: w(a+16)
            if S2[g(q+20)]=='overlay':
                for old,new in(('isGame',k),('versionCode',k+1)):
                    if S2[g(a+4)]==old: struct.pack_into('<I',body,a+4,new); done+=1
            at.append(bytes(body[a:a+asz]))
        key=lambda x:ids2[struct.unpack_from('<I',x,4)[0]] if struct.unpack_from('<I',x,4)[0]<len(ids2) else 1<<32
        body[q+16+ast:q+16+ast+asz*ac]=b''.join(sorted(at,key=key))
    q+=s
assert done==2,done
data=b'';off=[]
for x in S2: off.append(len(data)); y=x.encode('utf-16le'); data+=struct.pack('<H',len(x))+y+b'\0\0'
data+=b'\0'*(-len(data)%4); hd=28+4*len(S2)
out=struct.pack('<HHIIIIII',1,28,hd+len(data),len(S2),0,0,hd,0)+struct.pack('<%dI'%len(off),*off)+data+struct.pack('<HHI',0x180,8,8+4*len(ids2))+struct.pack('<%dI'%len(ids2),*ids2)+bytes(body)
out=struct.pack('<HHI',3,8,8+len(out))+out
with zipfile.ZipFile(dst,'w') as f:
    for i in z.infolist():
        c=zipfile.ZIP_STORED if i.filename=='resources.arsc' else zipfile.ZIP_DEFLATED; f.writestr(zipfile.ZipInfo(i.filename,(2009,1,1,0,0,0)),out if i.filename=='AndroidManifest.xml' else z.read(i.filename),c)
