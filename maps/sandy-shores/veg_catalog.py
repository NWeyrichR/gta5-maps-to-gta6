"""veg_catalog.py [regex]: GTA VI's models that match, from out/cat: name, kind of file, size (box), distance, flags, times placed -> out/veg_vi.txt"""
import sys,struct,re,glob
sys.path[:0]=['D:/VC2VI/tools','D:/VC2VI/pylib'];from make_test_zmap import joaat
rx=re.compile(sys.argv[1] if len(sys.argv)>1 else '^veg_');N={}
for f in glob.glob('D:/SANDY/out/names_*.txt'):
    for l in open(f):
        p=l.split()
        if len(p)==3 and rx.search(p[0]): N[joaat(p[0])]=(p[0],p[1])
U={}
for f in glob.glob('D:/SANDY/out/cat/uses_?.txt'):
    for l in open(f): p=l.split();h=int(p[0],16);U[h]=U.get(h,0)+int(p[2])
T={}
for f in glob.glob('D:/SANDY/out/cat/types_?.bin'):
    d=open(f,'rb').read()
    for o in range(0,len(d)-0xBF,0xC0):
        h,=struct.unpack_from('<I',d,o+0x78)
        if h in N and (h not in T or 1<struct.unpack_from('<f',d,o+0x38)[0]<5000 and struct.unpack_from('<f',d,o+0x40)[0]<struct.unpack_from('<f',d,o+0x4C)[0]): T[h]=d[o:o+0xB8]
with open('D:/SANDY/out/veg_vi.txt','w') as o:
    for h,t in sorted(T.items(),key=lambda x:N[x[0]][0]):
        o.write('%s %s '%N[h]+' '.join('%.2f'%x for x in struct.unpack_from('<3f',t,0x40)+struct.unpack_from('<3f',t,0x4C))+' lod %.0f flags %x type %d placed %d\n'%(struct.unpack_from('<f',t,0x38)[0],struct.unpack_from('<I',t,0x68)[0],t[0x84],U.get(h,0)))
print(len(N),'names',len(T),'with a type')
