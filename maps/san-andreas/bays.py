"""bays.py: every painted parking bay of San Andreas. The lines are part of the ground's pictures; BAYS says where in the picture the middle of a bay is (u, v)
and how wide a bay is in u. Each triangle that wears the picture carries it into the world. Result work/life/bays.pickle: [(x, y, z, heading, width, length)]"""
import sys
from whole import *
BAYS={**{t:([(.25,.5),(.75,.5)],.5,1.) for t in('ws_carpark1','ws_carparknew1','concretedust2_line','ws_carparkmanky2')},'ws_carparknew5':([(.25,.24),(.75,.24)],.5,.49),
      'parking2':([(.155+.25*i,.4) for i in range(4)],.25,.65),'dt_carpark_line_texture':([(.5,.5)],1.,1.),'sl_dtcparklines1':([(.5,.5)],1.,1.)}
F_='D:/SADLC/work/life/bays.pickle'
def find():
    d=data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');M={};out=[];st=collections.defaultdict(list)
    for k in d['near']:
        p=P[k];m=D[p[0]][0]
        if p[4]>900: continue
        if m not in M:
            M[m]=[]
            try: parts=clump(g.get(m+'.dff'))
            except Exception: parts=[]
            for _,F,q in parts:
                if not len(q['tri']) or not q['uv']: continue
                for a,mt in enumerate(q['mats']):
                    if mt['tex'] in BAYS and (q['tm']==a).any(): t=q['tri'][q['tm']==a];M[m].append((mt['tex'],q['pos'][t].astype(float),np.asarray(q['uv'][0],float)[t]))
        for t,X,U in M[m]:
            C,wu,lv=BAYS[t];X=X@turn(p[5:9]).T+np.array(p[2:5])+OFF
            for x,u in zip(X,U):
                e=np.array([u[1]-u[0],u[2]-u[0]])
                if abs(np.linalg.det(e))<1e-9: continue
                J=np.linalg.solve(e,np.array([x[1]-x[0],x[2]-x[0]]))                  # rows: metres of the world for one picture in u, in v
                n=np.cross(J[0],J[1]);n/=np.linalg.norm(n)
                if abs(n[2])<.97: continue
                w,l=np.linalg.norm(J[0])*wu,np.linalg.norm(J[1])*lv;st[t].append((w,l,np.linalg.norm(n)))
                lo,hi=np.floor(u.min(0)).astype(int),np.ceil(u.max(0)).astype(int)
                if (hi-lo).max()>80: continue
                for i in range(lo[0],hi[0]+1):
                    for j in range(lo[1],hi[1]+1):
                        for cu,cv in C:
                            b=np.linalg.solve(e.T,np.array([i+cu,j+cv])-u[0])
                            if b.min()>=-1e-6 and b.sum()<=1+1e-6: z=x[0]+b[0]*(x[1]-x[0])+b[1]*(x[2]-x[0]);out.append((*z,math.degrees(math.atan2(-J[1][0],J[1][1]))%360,w,l,t))
    return out,st
if __name__=='__main__':
    o,st=find()
    for t,v in st.items(): v=np.array(v);print(t,len(v),'triangles; width',np.percentile(v[:,0],(5,25,50,75,95)).round(2),'length',np.percentile(v[:,1],(5,25,50,75,95)).round(2),'bays',sum(q[6]==t for q in o))
    good=[q for q in o if 2.2<=q[4]<=5.5 and 3.8<=q[5]<=9.5];S={}
    for q in good: S.setdefault((round(q[0]),round(q[1]),round(q[2]/2)),q)
    good=list(S.values());pickle.dump(good,open(F_,'wb'));print(len(o),'found, kept',len(good));print(collections.Counter(q[6] for q in good))
    from v2vi import metafile
    A=np.array([q[:4] for q in good]);r=[];near=0;n=0
    for _,q in json.load(open('D:/SADLC/work/life/pop/new/parked.json')):
        for b in metafile.parse(vi_body.unstored(open(q,'rb').read())[0]).array(0x1C0,0x50):
            v=struct.unpack('<QII32s4fIIQ',b);n+=1;k=np.argmin(((A[:,:3]-np.array(v[4:7]))**2).sum(1));e=np.linalg.norm(A[k,:3]-np.array(v[4:7]))
            if e<3.5: near+=1;r.append((math.degrees(v[7])-A[k,3]+90)%180-90)
    print('of',n,'cars at a bay',near,'; their angle to its lines',np.histogram(r,bins=[-90,-60,-30,-10,-3,3,10,30,60,90]))
