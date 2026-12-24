"""stock_fields.py flags lo hi: for stock drawable types with these flags and radius lo..hi: the common values of each 4-byte field that is not a name, a size or a box"""
import glob,struct,collections,sys
F,lo,hi=int(sys.argv[1],0),float(sys.argv[2]),float(sys.argv[3]);C=collections.defaultdict(collections.Counter);n=same=0
for f in sorted(glob.glob('D:/SANDY/out/cat/types_?.bin')):
    d=open(f,'rb').read();o=0
    while o+0xC0<=len(d):
        a=struct.unpack_from('<7f',d,o+0x40);r=struct.unpack_from('<f',d,o+0x64)[0];t=struct.unpack_from('<I',d,o+0x84)[0];l=struct.unpack_from('<f',d,o+0x38)[0]
        if not(0<t<6 and 0<=l<30000 and 0<=r<20000 and all(-20000<x<20000 for x in a) and all(a[k]<=a[k+3]+.01 for k in range(3))): o+=8;continue
        if t==2 and lo<=r<hi and struct.unpack_from('<I',d,o+0x68)[0]==F:
            n+=1
            for q in (0,4,0x18,0x1C,0x28,0x2C,0x30,0x34,0x3C,0x68,0x6C,0x74,0x7C,0x80,0x8C,0x90,0x94,0x98,0x9C,0xA0,0xA4,0xA8,0xAC,0xB0,0xB4): C[q][struct.unpack_from('<I',d,o+q)[0]]+=1
            k=struct.unpack_from('<3Q',d,o+8);C['+10 key'][ 'zero' if not k[1] else 'as +08' if k[1]==k[0] else 'other']+=1;C['+20 key']['zero' if not struct.unpack_from('<Q',d,o+0x20)[0] else 'as +08' if struct.unpack_from('<Q',d,o+0x20)[0]==k[0] else 'other']+=1
            C['hd']['= lod' if abs(struct.unpack_from('<f',d,o+0x70)[0]-l)<.1 else round(struct.unpack_from('<f',d,o+0x70)[0],-1)]+=1;C['lod'][round(l,-1)]+=1
            C['asset name'][struct.unpack_from('<I',d,o+0x88)[0]==struct.unpack_from('<I',d,o+0x78)[0]]+=1
        o+=0xC0
print('types',n)
for q in C: print(hex(q) if isinstance(q,int) else q,[(hex(v) if isinstance(v,int) and not isinstance(v,bool) else v,round(c/n,3)) for v,c in C[q].most_common(4)])
