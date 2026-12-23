"""mem_size.py: memory of the built pieces once unpacked (system + graphics pages), per tile and in total"""
import glob,os,re,struct,sys,collections
def size(f):
    _,s,g=struct.unpack('<III',open(f,'rb').read(16)[4:]);d=lambda v:(v&0x7FFF0000)+(v&0xFFF0);return d(s)/1e6,d(g)/1e6
for n,p in (('full','D:/SANDY/out/ny/tiles/*.zdr'),('simple','D:/SANDY/out/far/zdr/*sarl*.zdr'),('around','D:/SANDY/out/far/zdr/*saro*.zdr'),('NY full','D:/VC2VI/out/ny/tiles/*.zdr'),('NY far','D:/VC2VI/out/far/zdr/*.zdr')):
    T=collections.defaultdict(float);S=G=0
    for f in glob.glob(p): a,b=size(f);S+=a;G+=b;T[re.sub('_[a-z]$','',os.path.basename(f)[:-4])]+=a+b
    v=sorted(T.values());print(f'{n:8} {len(v)} tiles  system {S:.0f} MB graphics {G:.0f} MB  median {v[len(v)//2]:.1f} max {v[-1]:.1f}',sorted(T.items(),key=lambda e:-e[1])[:3])
    if n in('full','NY full'):
        C={tuple(map(int,re.search(r'_(\d+)_m(\d+)',k).groups())):x for k,x in T.items()}
        for r in (390,550): print('   worst within',r,round(max(sum(x for (a,b),x in C.items() if ((a-i)**2+(b-j)**2)**.5*200<r) for i,j in C)))
