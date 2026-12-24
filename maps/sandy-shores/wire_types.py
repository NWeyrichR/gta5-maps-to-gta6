"""wire_types.py: field by field, GTA VI's own wire types and placements against ours."""
import sys,struct,glob,os,zlib,collections
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/pylib']
from meta7a import Meta
import mm3
names={mm3.mm3_64(l.strip()):l.strip() for l in open('D:/SANDY/out/cable_names.txt') if l.strip()}
def load(f):
    d=open(f,'rb').read();return zlib.decompress(d[16:],-15) if d[:4]==b'RSC8' else d
def rows(d,h):
    m=Meta(d)
    if h not in m.structs: return
    n=m.structs[h]['size']
    for b in m.blocks:
        if b['hash']!=h: continue
        o=b['ptr']&0xfffffff
        for i in range(b['size']//n): yield d[o+i*n:o+i*n+n]
def show(title,S,U,n):
    print(title,'stock',len(S),'ours',len(U))
    for o in range(0,n,4):
        a=collections.Counter(x[o:o+4].hex() for x in S);b=collections.Counter(x[o:o+4].hex() for x in U)
        if a!=b: print(hex(o),'stock',len(a),a.most_common(3),'| ours',len(b),b.most_common(3))
Q=lambda x,o:struct.unpack_from('<Q',x,o)[0]
st,sp=[],[]
for f in sorted(glob.glob('D:/SANDY/out/cable_types/*.sys')):
    d=load(f)
    try:
        st+=[x for x in rows(d,0x82D6FC83) if Q(x,8) in names];sp+=[x for x in rows(d,0xCE501483) if Q(x,0x20) in names or Q(x,8) in names or Q(x,0x18) in names]
    except Exception as e: print(os.path.basename(f),repr(e))
ours={mm3.mm3_64(os.path.basename(f)[:-4]) for f in glob.glob('D:/SANDY/out/ny/tiles/*_w.zdr')};ot,op=[],[]
for f in sys.argv[1:]:
    d=load(f);ot+=[x for x in rows(d,0x82D6FC83) if Q(x,8) in ours];op+=[x for x in rows(d,0xCE501483) if any(Q(x,o) in ours for o in range(0,0x40,8))]
show('TYPES',st,ot,0xB8);show('PLACES',sp,op,0x90)
