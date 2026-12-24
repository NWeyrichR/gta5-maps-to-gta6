"""stock_types.py: flags of GTA VI's own drawable types by size, from out/cat/types_*.bin (0xB8 bytes per type + 8; some records are cut short, so it finds its place again), each weighed once, and how often they are placed"""
import glob,struct,collections
S=struct.Struct('<Qf');T={};U=collections.Counter();bad=0
for f in glob.glob('D:/SANDY/out/cat/uses_?.txt'):
    for l in open(f): p=l.split();U[int(p[0],16)]+=int(p[2])
for f in sorted(glob.glob('D:/SANDY/out/cat/types_?.bin')):
    d=open(f,'rb').read();o=0
    while o+0xC0<=len(d):
        a=struct.unpack_from('<7f',d,o+0x40);r=struct.unpack_from('<f',d,o+0x64)[0];t=struct.unpack_from('<I',d,o+0x84)[0];l=struct.unpack_from('<f',d,o+0x38)[0]
        if 0<t<6 and 0<=l<30000 and 0<=r<20000 and all(-20000<x<20000 for x in a) and all(a[k]<=a[k+3]+.01 for k in range(3)):
            h=struct.unpack_from('<I',d,o+0x78)[0]
            if h not in T: T[h]=(r,l,struct.unpack_from('<I',d,o+0x68)[0],t,struct.unpack_from('<f',d,o+0x70)[0],struct.unpack_from('<I',d,o+0x3C)[0])
            o+=0xC0
        else: o+=8;bad+=1
print('types',len(T),'steps to find the place',bad,'placed',sum(h in U for h in T))
for lo,hi in ((0,3),(3,10),(10,30),(30,80),(80,400),(400,20000)):
    L=[(x,U[h]) for h,x in T.items() if lo<=x[0]<hi and x[3]==2 and U[h]]
    if L: print('radius %d-%d: %d drawables placed, dynamic (0x20000) %.2f'%(lo,hi,len(L),sum(x[2]>>17&1 for x,_ in L)/len(L)),collections.Counter(hex(x[2]) for x,_ in L).most_common(7))
L=[x for h,x in T.items() if 30<=x[0]<400 and x[3]==2 and U[h]]
print('bits, radius 30-400:',[(hex(1<<b),round(sum(x[2]>>b&1 for x in L)/len(L),3)) for b in range(32) if sum(x[2]>>b&1 for x in L)>len(L)*.01]);print('hd distance',collections.Counter(round(x[4]) for x in L).most_common(6),'+0x3C',collections.Counter(hex(x[5]) for x in L).most_common(4))
P={}
for f in glob.glob('D:/SANDY/out/cat/uses_?.txt'):
    for l in open(f): p=l.split();P.setdefault(int(p[0],16),[]).append((int(p[6],16),float(p[5]),int(p[2])))
for name,F in (('static 0x80',lambda x:x[2]==0x80),('static 0x20000080',lambda x:x[2]==0x20000080),('0x20000001',lambda x:x[2]==0x20000001),('props 0x20200a0',lambda x:x[2]==0x20200a0)):
    for lo,hi in ((3,20),(20,400)):
        C=collections.Counter();D=collections.Counter()
        for h,x in T.items():
            if x[3]==2 and lo<=x[0]<hi and F(x):
                for fl,lod,n in P.get(h,()): C[hex(fl)]+=1;D['lod %s'%('-1' if lod<0 else 'as type' if abs(lod-x[1])<1 else 'other')]+=1
        print(name,'radius',lo,hi,'placement flags',C.most_common(8),D.most_common(3))
