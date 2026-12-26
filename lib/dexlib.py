"""Small read-only dex reader: definitions, references and who uses them."""
import struct,zipfile
LEN=[1]*256
def _s(r,n):
    for i in r: LEN[i]=n
_s([0x02,0x05,0x08,0x13,0x15,0x16,0x19,0x1a,0x1c,0x1f,0x20,0x22,0x23,0x29],2); _s([0x03,0x06,0x09,0x14,0x17,0x1b,0x24,0x25,0x26,0x2a,0x2b,0x2c],3); LEN[0x18]=5
_s(range(0x2d,0x3e),2); _s(range(0x44,0x6e),2); _s(range(0x6e,0x73),3); _s(range(0x74,0x79),3); _s(range(0x90,0xb0),2); _s(range(0xd0,0xe3),2); LEN[0xfa]=4; LEN[0xfb]=4; LEN[0xfc]=3; LEN[0xfd]=3; LEN[0xfe]=2; LEN[0xff]=2
class Dex:
    def __init__(s,b,name=''):
        s.b=b; s.name=name; assert b[:4]==b'dex\n',b[:8]
        u=lambda o:struct.unpack_from('<I',b,o)[0]
        n,o=u(56),u(60); s.S=[s._str(u(o+4*i)) for i in range(n)]
        n,o=u(64),u(68); s.T=[s.S[u(o+4*i)] for i in range(n)]
        n,o=u(72),u(76); s.P=[]
        for i in range(n):
            _,r,p=struct.unpack_from('<III',b,o+12*i); a=[]
            if p: a=[s.T[x] for x in struct.unpack_from('<%dH'%u(p),b,p+4)]
            s.P.append('('+''.join(a)+')'+s.T[r])
        n,o=u(80),u(84); s.F=[]
        for i in range(n): c,t,m=struct.unpack_from('<HHI',b,o+8*i); s.F.append((s.T[c],s.S[m],s.T[t]))
        n,o=u(88),u(92); s.M=[]
        for i in range(n): c,p,m=struct.unpack_from('<HHI',b,o+8*i); s.M.append((s.T[c],s.S[m],s.P[p]))
        n,o=u(96),u(100); s.C={}
        for i in range(n):
            c,acc,sup,itf,_,_,cd,_=struct.unpack_from('<8I',b,o+32*i); I=[]
            if itf: I=[s.T[x] for x in struct.unpack_from('<%dH'%u(itf),b,itf+4)]
            fs,ms=s._cd(cd) if cd else ([],[])
            s.C[s.T[c]]=dict(acc=acc,sup=s.T[sup] if sup!=0xffffffff else None,itf=I,f=fs,m=ms)
    def _ul(s,o):
        r=sh=0
        while 1:
            x=s.b[o]; o+=1; r|=(x&127)<<sh; sh+=7
            if x<128: return r,o
    def _str(s,o):
        _,o=s._ul(o); return s.b[o:s.b.index(0,o)].decode('utf-8','replace')
    def _cd(s,o):
        c=[]
        for _ in range(4): x,o=s._ul(o); c.append(x)
        fs=[];ms=[]
        for k in c[:2]:
            i=0
            for _ in range(k): d,o=s._ul(o); a,o=s._ul(o); i+=d; fs.append((i,a))
        for k in c[2:]:
            i=0
            for _ in range(k): d,o=s._ul(o); a,o=s._ul(o); q,o=s._ul(o); i+=d; ms.append((i,a,q))
        return fs,ms
    def walk(s):
        """yield (caller, kind, index, opcode)"""
        for cn,c in s.C.items():
            for mi,_,q in c['m']:
                if not q: continue
                n=struct.unpack_from('<I',s.b,q+12)[0]; w=struct.unpack_from('<%dH'%n,s.b,q+16); i=0
                while i<n:
                    x=w[i]; op=x&255
                    if op==0 and x in(0x100,0x200,0x300):
                        if x==0x100: i+=w[i+1]*2+4
                        elif x==0x200: i+=w[i+1]*4+2
                        else: i+=((w[i+1]*(w[i+2]|w[i+3]<<16))+1)//2+4
                        continue
                    if op in(0x1c,0x1f,0x20,0x22,0x23,0x24,0x25): yield s.M[mi],'t',w[i+1],op
                    elif 0x52<=op<=0x6d: yield s.M[mi],'f',w[i+1],op
                    elif 0x6e<=op<=0x72 or 0x74<=op<=0x78: yield s.M[mi],'m',w[i+1],op
                    elif op in(0x1a,0x1b): yield s.M[mi],'s',w[i+1]|(w[i+2]<<16 if op==0x1b else 0),op
                    i+=LEN[op]
                assert i==n,(s.M[mi],i,n)
def load(p):
    if open(p,'rb').read(4)==b'dex\n': return [Dex(open(p,'rb').read(),p)]
    z=zipfile.ZipFile(p); return [Dex(z.read(n),f'{p}!{n}') for n in sorted(z.namelist()) if n.endswith('.dex')]
class Index:
    def __init__(s): s.c={}
    def add(s,dexes,tag):
        for d in dexes:
            for n,c in d.C.items():
                if n not in s.c: s.c[n]=dict(tag=tag,acc=c['acc'],sup=c['sup'],itf=c['itf'],f={(d.F[i][1],d.F[i][2]):a for i,a in c['f']},m={(d.M[i][1],d.M[i][2]):a for i,a,_ in c['m']},code={(d.M[i][1],d.M[i][2]) for i,_,q in c['m'] if q})
    def find(s,cn,kind,sig):
        """'ok' | 'noclass:<X>' | 'nomember'"""
        seen=set(); st=[cn]; miss=None
        while st:
            x=st.pop()
            if x is None or x in seen: continue
            seen.add(x); c=s.c.get(x)
            if not c: miss=miss or x; continue
            if sig in c[kind]: return 'ok:'+x
            st+=[c['sup']]+c['itf']
        return 'noclass:'+miss if miss else 'nomember'
