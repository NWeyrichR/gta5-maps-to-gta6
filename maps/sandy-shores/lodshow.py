"""lodshow.py x y: tiles near a place: is the full version there (drawable, alpha) or the simple one?"""
import sys,struct,re,glob,os,math
sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
g=Game();S=g.base+0xA024230;pool=g.q(S+0x38);X,Y=float(sys.argv[1]),float(sys.argv[2])
def ents(s):
    c=g.q(pool+0x30*s);m=g.d(c+0x10)&0xffff;return struct.unpack(f'<{m}Q',g.rd(g.q(c+8),8*m))
N={}
for f in glob.glob('D:/SANDY/out/ny/tiles/*.zdr')+glob.glob('D:/SANDY/out/far/zdr/*sarl*.zdr'):
    n=os.path.basename(f)[:-4];m=re.match(r'vc2vi_(ss|sarl)_(\d+)_m(\d+)',n)
    if m:
        x,y=-700+200*int(m[2]),9450-200*int(m[3]);d=math.dist((x,y),(X,Y))
        if d<420: N[g.info(n)]=(d,n)
R=[]
for w,s in(('near',15417),('far',16932)):
    for e in ents(s):
        if not e: continue
        r=g.rd(e,0x160);a=struct.unpack_from('<Q',r,32)[0]
        if a in N: R.append((*N[a],hex(e),r[0x90],hex(struct.unpack_from('<Q',r,0x68)[0]),struct.unpack_from('<f',r,0xE0)[0]))
for q in sorted(R): print('%4.0f m %-22s %s alpha %3d  %s'%q[:5])
print(len(R),'of',len(N))
