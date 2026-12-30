"""entrances.py : every entrance of San Andreas (enex lines): where its doorway is in the wall outside and in the wall inside. Result: work/interiors/entrances.json"""
import sys,glob
_a=sys.argv[:];sys.argv=['x']
from interiors import *
sys.argv=_a
def lines():
    """[dict]: at = the marker, out = where one stands after coming through, deg = the way one looks then (away from the door), inside = interior number (0: the street)"""
    E=[]
    for f in glob.glob(G+'data/maps/**/*.ipl',recursive=True):
        on=False
        for l in open(f,errors='ignore'):
            l=l.strip()
            if l=='enex': on=True;continue
            if l=='end': on=False
            if on and l and l[0]!='#':
                a=[x.strip() for x in l.split(',')];v=[float(x) for x in a[:11]];E.append(dict(name=a[13].strip('"'),at=v[:3],turn=v[3],size=v[4:6],out=v[7:10],deg=v[10],inside=int(a[11]),flags=int(a[12])))
    return E
class Near:
    """triangles near a place, from drawn models"""
    def __init__(s,P,D,g):
        s.P=[p for p in P if p[0] in D];s.D,s.g=D,g;s.xy=np.array([p[2:4] for p in s.P]);s.c={};s.w={};s.r={}
    def model(s,i):
        if i not in s.c:
            o=[]
            try:
                for _,F,q in plain(s.g.get(s.D[i][0]+'.dff')):
                    v=np.asarray(q['pos']);o.append(v[np.asarray(q['tri'])] if len(q['tri']) else np.zeros((0,3,3)))
            except Exception: pass
            s.c[i]=np.concatenate(o) if o else np.zeros((0,3,3));s.r[i]=float(np.abs(s.c[i].reshape(-1,3)[:,:2]).max()*1.5) if len(s.c[i]) else 0.
        return s.c[i]
    def around(s,at,reach=6.,far=260.):
        o=[];d=np.linalg.norm(s.xy-np.array(at[:2]),axis=1)
        for k in np.nonzero(d<far)[0]:
            p=s.P[k];n=s.D[p[0]][0]
            if n.startswith('lod'): continue
            t=s.model(p[0])
            if not len(t) or d[k]>s.r[p[0]]+reach: continue
            w=t@turn(p[5:9]).T+np.array(p[2:5]);h=((w.min(1)<np.array(at)+reach)&(w.max(1)>np.array(at)-reach)).all(1)
            if h.any(): o.append((k,w[h]))
        return o
def hit(T,o,d):
    """distance along the ray to the first triangle (either side), or inf"""
    e1,e2=T[:,1]-T[:,0],T[:,2]-T[:,0];p=np.cross(d,e2);det=(e1*p).sum(1)
    with np.errstate(all='ignore'):
        s=o-T[:,0];u=(s*p).sum(1)/det;q=np.cross(s,e1);v=(q@d)/det;t=(e2*q).sum(1)/det
    ok=(np.abs(det)>1e-9)&(u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001)&(t>0);return np.where(ok,t,np.inf)
def doorway(e,near):
    """the wall behind the one who has just come through: rays from where they stand, backwards. -> dict or a reason"""
    a=math.radians(e['deg']);n=np.array([-math.sin(a),math.cos(a),0.]);side=np.array([math.cos(a),math.sin(a),0.]);o=np.array(e['out']);L=near.around(o)
    if not L: return 'nothing there'
    T=np.concatenate([t for _,t in L]);who=np.concatenate([[k]*len(t) for k,t in L]);R=[]
    for h in(.6,1.1,1.6):
        for x in(-.4,0.,.4):
            t=hit(T,o+side*x+np.array([0,0,h]),-n);i=int(np.argmin(t));R.append((float(t[i]),who[i]))
    f=hit(T,o+np.array([0,0,.8]),np.array([0,0,-1.]));f=float(o[2]+.8-f.min()) if np.isfinite(f.min()) else None
    t=np.array([r[0] for r in R]);w=np.isfinite(t)&(t<5.5)
    if w.sum()<3: return 'no wall behind'
    m=float(np.median(t[w]));c=o-n*m;k=(np.array(e['at'])-c)@side
    return dict(sill=(c+side*float(np.clip(k,-1.5,1.5))).tolist(),deg=e['deg'],dist=round(m,2),spread=round(float(t[w].max()-t[w].min()),2),floor=f,shift=round(float(k),2),models=sorted({near.D[near.P[r[1]][0]][0] for r,q in zip(R,w) if q}))
def leaf(e,x,near):
    """the exact opening, from the door that fills it: all door pieces that touch each other in the wall's plane. -> dict(at: middle of the sill, half, high, deg, gone: the pieces), or a reason"""
    if isinstance(x,str): return x
    if not any('door' in m for m in x['models']): return 'no door piece'
    a=math.radians(e['deg']);n=np.array([-math.sin(a),math.cos(a),0.]);side=np.array([math.cos(a),math.sin(a),0.]);o=np.array(x['sill']);C=[]
    for k,t in near.around(o,4.):
        m=near.D[near.P[k][0]][0]
        if 'door' not in m: continue
        w=(near.model(near.P[k][0])@turn(near.P[k][5:9]).T+np.array(near.P[k][2:5])-o).reshape(-1,3);u=np.c_[w@side,w@n,w[:,2]];C.append((k,m,u.min(0),u.max(0)))
    C=[c for c in C if c[3][1]-c[2][1]<.9 and abs(c[2][1]+c[3][1])/2<1. and c[3][2]>1.2 and c[2][2]<1.]      # thin, in the wall, standing
    if not C: return 'door not flat'
    b=min(C,key=lambda c: abs(c[2][0]+c[3][0])/2);S=[b];more=True
    while more:
        more=False
        for c in C:
            if c not in S and any(c[2][0]<s_[3][0]+.25 and c[3][0]>s_[2][0]-.25 and abs(c[2][1]-s_[2][1])<.3 for s_ in S): S.append(c);more=True
    lo,hi=np.min([c[2] for c in S],0),np.max([c[3] for c in S],0);mid=o+side*(lo[0]+hi[0])/2+n*(lo[1]+hi[1])/2;d=[near.P[c[0]] for c in S]
    return dict(at=[float(mid[0]),float(mid[1]),float(o[2]+lo[2])],half=float(hi[0]-lo[0])/2,high=float(hi[2]-lo[2]),deg=((e['deg']+180)%360)-180,gone=[(near.D[p[0]][0],p[2],p[3],p[4]) for p in d])
def by_marker(e,x,near):
    """leaf(), and where that finds none: the door piece that stands at the marker itself. The way one looks after coming out is often not the way the door looks, and some stand metres away from it"""
    y=leaf(e,x,near)
    if not isinstance(y,str): return y
    at=np.array(e['at']);C=[]
    for k,t in near.around(at,3.):
        p=near.P[k];m=near.D[p[0]][0]
        if 'door' not in m: continue
        L=near.model(p[0]).reshape(-1,3);lo,hi=L.min(0),L.max(0);s=hi-lo
        if not(min(s[:2])<.6 and .9<max(s[:2])<2.2 and 2.<s[2]<3.2): continue
        M=turn(p[5:9]);c=M@((lo+hi)/2)+np.array(p[2:5]);n=M@(np.array([0,1.,0]) if s[1]<s[0] else np.array([1.,0,0]));v=at-c
        if abs(n[2])>.1 or np.hypot(*v[:2])>2.6 or abs(v[2]-(-s[2]/2+1.))>1.8: continue
        C.append((np.hypot(*v[:2]),c-[0,0,s[2]/2],n if n@v>0 else -n))
    if not C: return y
    _,c,n=min(C,key=lambda q: q[0]);d=math.degrees(math.atan2(-n[0],n[1]));z=leaf(dict(e,deg=d),dict(models=['door'],sill=c.tolist()),near);return y if isinstance(z,str) else z
if __name__=='__main__':
    E=lines();d=airport.data();i_=inner();A=Near(d['P'],d['D'],Both());I=Near([p for p in i_['P']],i_['D'],Inner());ins={}
    for e in E:
        if e['inside'] and e['name'] not in ins: ins[e['name']]=e
    R=[];bad=collections.Counter();room={}
    for e in E:
        if e['inside'] or not e['name'] or e['name'] not in ins: continue
        b=ins[e['name']];N=A if b['at'][2]<900 else I
        if e['name'] not in room: room[e['name']]=by_marker(b,doorway(b,N),N)
        y=by_marker(e,doorway(e,A),A);x=room[e['name']];bad[('street',y if isinstance(y,str) else 'ok')]+=1;ok=not isinstance(y,str) and not isinstance(x,str);bad['both']+=ok
        R.append(dict(name=e['name'],n=b['inside'],real=bool(b['at'][2]<900),outside=y,within=x,street=e['out'],room=b['out']))
    print(bad,len({r['name'] for r in R if not isinstance(r['outside'],str) and not isinstance(r['within'],str)}),'rooms')
    for n,x in sorted(room.items()): print(n,x if isinstance(x,str) else ('half',round(x['half'],2),'high',round(x['high'],2),[g_[0] for g_ in x['gone']]),collections.Counter((round(r['outside']['half'],1),round(r['outside']['high'],1)) for r in R if r['name']==n and not isinstance(r['outside'],str)).most_common(4))
    json.dump(R,open(IN+'entrances.json','w'))
