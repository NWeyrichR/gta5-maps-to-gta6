"""how light the surfaces of every room are, by area: the lamps of a white room must be weaker -> work/interiors/albedo.json {room: 0..1}"""
import sys;sys.argv=['x']
from interiors import *
import dff,mesh
def one(name):
    g=Inner();D=inner()['D'];tex={};s=w=0
    def mean(td,t):
        k=(td,t)
        if td not in tex:
            tex[td]={}
            try:
                for n_,x in dff.txd(g.get(td+'.txd')).items():
                    try: p=np.asarray(mesh.pixels(x),float)/255;a=p[...,3:4]>.5 if p.shape[-1]>3 else np.ones(p.shape[:-1]+(1,));tex[td][n_.lower()]=float((((p[...,:3]**2.2)*a).sum((0,1))/max(a.sum(),1)).dot([.21,.72,.07]))
                    except Exception as e: tex[td].setdefault('!',repr(e))
            except Exception as e: tex[td]['!']=repr(e)
        return tex[td].get(t)
    for p,m in pickle.load(open(IN+'cast.pickle','rb'))[name]:
        for _,F,r in mesh_of(name,p,m,g):
            T=np.asarray(r['pos'])[np.asarray(r['tri'])];A=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2
            for k in np.unique(r['tm']):
                M=r['mats'][int(k)];t=(M.get('tex') or M.get('texture') or '') if isinstance(M,dict) else M[0];t=t[0] if isinstance(t,(tuple,list)) else t;v=mean(D[p[0]][1],str(t).lower());a=A[np.asarray(r['tm'])==k].sum()
                if v is not None: s+=v*a;w+=a
    return name,s/max(w,1e-6),w,[v.get('!') for v in tex.values() if v.get('!')][:1]
if __name__=='__main__':
    from multiprocessing import Pool
    with Pool(7) as p: R=p.map(one,sorted(I_))
    json.dump({r[0]:round(float(r[1]),4) for r in R},open(IN+'albedo.json','w'))
    print(*['%s %.3f (%.0f m2)%s'%(r[0],r[1],r[2],r[3] or '') for r in sorted(R,key=lambda r:r[1])],sep='\n')
