"""checks the mesh writer on Grove Street's houses: geometry, box, normals, pictures"""
import sys,os,time;sys.path[:0]=['D:/SADLC/tools','D:/VDLC/ext/v2vi']
from sa import *
from dff import *
import mesh
from v2vi import parts
g=Img(G+'models/gta3.img');O='D:/SADLC/work/t/';os.makedirs(O,exist_ok=True);TX=txd(g.get('contachou1_lae2.txd'))
for n in('carlshou1_lae2','sweetshou1_lae2','lae2_roads89'):
    t=time.time();c=clump(g.get(n+'.dff'));b=mesh.gltf(c,O+n+'.gltf',set(),'none');gl,ms=parts.load(O+n+'.gltf')
    p=ms[0];N=[x for q in p for x in q['NORMAL']];L=[sum(v*v for v in x)**.5 for x in N]
    print(n,[a[0] for a in c],'parts',len(p),'triangles',sum(len(q['indices']) for q in p)//3,'of',sum(len(a[2]['tri']) for a in c),'box',b[0].round(1),b[1].round(1),'normals',round(min(L),3),round(max(L),3),'invalid',parts.invalid(O+n+'.gltf'),round(time.time()-t,2),'s')
W=[]
for n,v in list(TX.items())[:12]: a=mesh.pixels(v);W.append(a[:128,:128] if min(a.shape[:2])>=128 else np.pad(a,((0,128-min(128,a.shape[0])),(0,128-min(128,a.shape[1])),(0,0)))[:128,:128])
s=np.concatenate([np.concatenate(W[k:k+6],1) for k in range(0,12,6)],0);s[:,:,3]=255;mesh.png(O+'tex.png',s.shape[1],s.shape[0],np.ascontiguousarray(s).tobytes());print(list(TX)[:12])
