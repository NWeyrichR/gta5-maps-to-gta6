"""halfway.py: finds objects whose table address stands in the form of the crash record (right 64 KB, small number in the low 16 bits), and counts the good ones (reads the running game)"""
import sys,time,collections
import numpy as np
from mem import M,regions
m=M();t0=time.time();hi=[(m.g+x)>>16 for x in (0x6200000,0x65E0000)];good=collections.Counter();low=collections.Counter();n=0
for a,s in regions(m):
    if not 0x100000000<=a<0x180000000: continue
    for c in range(0,s,1<<24):
        b=m.r(a+c,min(1<<24,s-c));v=np.frombuffer(b[:len(b)//8*8],dtype='<u8');n+=len(b)
        for k,h in zip(('620','65E'),hi):
            w=np.nonzero((v>>np.uint64(16))==h)[0]
            if len(w):
                l=v[w]&np.uint64(0xFFFF);sm=l<0x400;good[k]+=int((~sm).sum())
                for i in w[sm]: low[(k,(a+c+int(i)*8)>>16<<16)]+=1
    if time.time()-t0>45: print('stopped early');break
print('base %x, %d MB in %.0f s'%(m.g,n>>20,time.time()-t0));print('good',dict(good),'halfway',sum(low.values()))
for (k,p),c in sorted(low.items())[:30]: print(k,'%x'%p,c)
