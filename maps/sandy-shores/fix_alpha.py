"""fix_alpha.py <tex.bin w h levels>...: cut-out textures keep their share of opaque pixels in every mip (thin twigs vanished with distance).
Reads and writes extract/all/tex and extract/far/tex."""
import sys
sys.path.insert(0,'D:/SANDY/tools')
from bc3a import alphas
R='D:/SANDY/extract/'
def scale(d,o,n,s):
    for i in range(o,o+n,16):
        a0,a1=d[i],d[i+1]; b0,b1=min(255,round(a0*s)),min(255,round(a1*s))
        if a0>a1 and b0<=b1: b0,b1=(255,254) if b0==255 else (b1+1,b1)
        d[i],d[i+1]=b0,b1
import os
for a in sys.argv[1:]:
    n,w,h,lv=a.split(','); w,h,lv=int(w),int(h),int(lv)
    src=R+f'all/tex/{n}.bin'; src=src if os.path.exists(src) else R+f'far/tex/{n}.bin'
    d=bytearray(open(src,'rb').read()); o=0; tgt=None; S=[]
    for m in range(lv):
        size=max(1,(w+3)//4)*max(1,(h+3)//4)*16
        if o+size>len(d) or w<8 or h<8: break
        px=sorted((x for r in alphas(d[o:o+size],w,h) for x in r),reverse=True); N=len(px); cov=sum(x>127 for x in px)/N; mean=sum(px)/255/N
        if tgt is None: tgt=max(cov,mean)
        if tgt>.98 or tgt<.002: break
        t=px[min(N-1,int(tgt*N))]
        if 0<t<128: s=min(8,130/t); scale(d,o,size,s); S.append(round(s,1))
        o+=size; w,h=max(1,w//2),max(1,h//2)
    for k in ('all','far'):
        if os.path.exists(R+f'{k}/tex/{n}.bin'): open(R+f'{k}/tex/{n}.bin','wb').write(d)
    if S: print(n[:40],round(tgt,3),S)
