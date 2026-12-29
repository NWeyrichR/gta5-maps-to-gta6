"""spots.py [x y]: busiest places of our scenes (or the scenes near x y) and an order that puts the player there, looking at them"""
import sys,glob,math,collections
sys.path[:0]=['D:/VC2VI/pylib','D:/VDLC/ext/v2vi','D:/SADLC/tools']
from v2vi import regions,vi_body
import pickle
kn={h:k for k,(c,h) in pickle.load(open('D:/SADLC/work/life/scene_names.pickle','rb')).items()}
P=[]
for f in glob.glob('D:/SADLC/work/life/pop/new/reg/spr_*.bin'):
    for k,w,fl,x,y,z,h,t in regions.read(vi_body.unstored(open(f,'rb').read())[0])[1]: P.append((x,y,z,math.degrees(h),kn.get(k,'%08X'%k)))
def near(x,y,r): return [p for p in P if math.dist(p[:2],(x,y))<r]
if len(sys.argv)>2:
    for p in sorted(near(float(sys.argv[1]),float(sys.argv[2]),40),key=lambda p: math.dist(p[:2],(float(sys.argv[1]),float(sys.argv[2])))): print(*[round(v,1) for v in p[:4]],p[4])
else:
    g=collections.Counter((int(p[0]//30),int(p[1]//30)) for p in P)
    for (i,j),n in g.most_common(400):
        q=near(i*30+15,j*30+15,21);c=[sum(p[k] for p in q)/len(q) for k in range(3)];print(n,[round(v,1) for v in c],collections.Counter(p[4] for p in q).most_common(5)) if n>=9 else None
