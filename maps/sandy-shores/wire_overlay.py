"""wire_overlay.py photo.png out.png camx,camy,camz tx,ty,tz fov: draws where every wire should be (one colour per tile) as an SVG-free point list for overlay.ps1,
and prints for every tile how many meshlets are in view. Output: text lines 'tile meshlet x1 y1 x2 y2 dist'."""
import sys,struct,glob,os,zlib,math
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/pylib'];import area
out,cam,tgt,fov=sys.argv[1],*[tuple(map(float,a.split(','))) for a in sys.argv[2:4]],float(sys.argv[4]);W,H=1280,720;B=area.bases()
f=[t-c for t,c in zip(tgt,cam)];l=math.hypot(*f);f=[x/l for x in f];r=[f[1],-f[0],0];l=math.hypot(*r);r=[x/l for x in r];u=[r[1]*f[2]-r[2]*f[1],r[2]*f[0]-r[0]*f[2],r[0]*f[1]-r[1]*f[0]];k=H/2/math.tan(math.radians(fov)/2)
def pr(p):
    d=[a-b for a,b in zip(p,cam)];z=sum(a*b for a,b in zip(d,f))
    return (W/2+k*sum(a*b for a,b in zip(d,r))/z,H/2-k*sum(a*b for a,b in zip(d,u))/z,z) if z>.3 else None
o=open(out,'w')
for q in sorted(glob.glob('D:/SANDY/out/ny/tiles/*_w.zdr')):
    t=os.path.basename(q)[9:-6];a,b=t.split('_m');a,b=int(a),-int(b);c=(a*200-700,b*200+9450,73+B.get((a,b),0.0))
    if math.dist(c[:2],cam[:2])>700: continue
    d=zlib.decompress(open(q,'rb').read()[16:],-15);U=lambda o:struct.unpack_from('<I',d,o)[0];n=U(0xe0+4*78)>>10;sl=next(s for s in range(2000,20000,16) if U(s+4)&0xff==0x26 and U(s)==0x3063);
    nm,nt=struct.unpack_from('<HH',d,0x698);io=U(0x388)&0xfffffff;seen=set()
    P=[tuple(x+y for x,y in zip(struct.unpack_from('<3f',d,sl+0x60+12*i),c)) for i in range(n)];m=sl+io+12;T=m+16*nm;M=T+4*nt
    for i in range(nt):
        w=U(T+4*i);j=w>>21;rs=struct.unpack_from('<H',d,m+16*j+4)[0];v=[struct.unpack_from('<H',d,M+2*(rs+(w>>s&127)))[0] for s in (0,7,14)]
        e=max(((x,y) for x in v for y in v),key=lambda e:math.dist(P[e[0]],P[e[1]]));A,Z=pr(P[e[0]]),pr(P[e[1]])
        if A and Z and any(-50<s[0]<W+50 and -50<s[1]<H+50 for s in (A,Z)): seen.add(j);o.write(f'{t} {j} {A[0]:.1f} {A[1]:.1f} {Z[0]:.1f} {Z[1]:.1f} {A[2]:.0f}\n')
    if seen: print(t,'meshlets',nm,'in view',len(seen))
