"""aloft.py : a room that is entered by a step into another place (docs/INTERIORS.md). The room itself stands high above its door, alone; at the door is only its picture. From inside one sees through the
doorway a still copy of the street, which stands up there too: this file makes it. The map's own models at the same places, higher; the few that reach into the room are cut.
  height(q)       how high the room of a doorway stands
  step_street()   maps, types, cut models, added to the rooms' pack (interiors.py pack)"""
import sys,json
LIST='D:/SADLC/work/interiors/aloft.json'               # the doors that are made so: [[x, y in SA], ...], or "all"
import os
CHOSEN=json.load(open(LIST)) if os.path.exists(LIST) else []
def chosen(at): return CHOSEN=='all' or any(abs(at[0]-x)<.5 and abs(at[1]-y)<.5 for x,y in CHOSEN)
AROUND=90.                                              # metres of street that are copied
SEEN=140.                                               # how far the copy is seen: less than any height, so nobody sees it from the street
WIDE=2.6
def _tops():
    import whole,numpy as np
    d=whole.data();box,_=whole.made();o=[]
    for k in d['near']:
        p=d['P'][k];b=box.get(d['D'][p[0]][0])
        if b: o.append((p[2],p[3],p[4]+b[1][2] if abs(p[8])>.99 or abs(p[5])+abs(p[6])<.1 else p[4]+max(map(abs,(*b[0],*b[1]))),max(math.dist(b[0][:2],(0,0)),math.dist(b[1][:2],(0,0)))))
    return np.array(o)
import math
_t=None
def height(at):
    """over everything that stands within 130 m, and at least 200 m"""
    global _t
    if _t is None: _t=_tops()
    import numpy as np
    w=np.hypot(_t[:,0]-at[0],_t[:,1]-at[1])<130+np.minimum(_t[:,3],60);return float(max(200.,math.ceil((_t[w,2].max() if w.any() else at[2])-at[2]+60)))
def clip(r,A,at,boxes):
    """a mesh without what lies in the boxes [(lowest, highest)] of the doorway's space; pos in the doorway's space = pos@A.T+at. None: nothing of it does"""
    import numpy as np
    P=np.asarray(r['pos'],float);T=np.asarray(r['tri']);n=len(P);keys=[k for k in('pos','nrm','col','night') if isinstance(r.get(k),np.ndarray) and len(r[k])==n];W=[np.asarray(r[k],float) for k in keys]+[np.asarray(u,float) for u in r['uv']]
    D=(P@A.T+at)[T];hit=np.zeros(len(T),bool)
    for lo,hi in boxes: hit|=((D.min(1)<hi)&(D.max(1)>lo)).all(1)
    if not hit.any(): return None
    new=[[] for _ in W];tri=[];tm=[];c=n
    for t in np.nonzero(hit)[0]:
        polys=[[tuple(w[v] for w in W) for v in T[t]]]
        for lo,hi in boxes:
            out=[]
            for Q in polys:
                rest=Q
                for k in range(3):
                    for side,s in((lo[k],1.),(hi[k],-1.)):
                        if len(rest)<3: break
                        d=[((v[0]@A.T+at)[k]-side)*s for v in rest];a,b=[],[]
                        for i,v in enumerate(rest):
                            j=(i+1)%len(rest);(b if d[i]>=0 else a).append(v)
                            if d[i]*d[j]<0: f=d[i]/(d[i]-d[j]);m=tuple(x+(y-x)*f for x,y in zip(v,rest[j]));a.append(m);b.append(m)
                        if len(a)>2: out.append(a)
                        rest=b
            polys=out
        for Q in polys:
            for v in Q:
                for l,x in zip(new,v): l.append(x)
            for i in range(1,len(Q)-1): tri.append((c,c+i,c+i+1));tm.append(np.asarray(r['tm'])[t])
            c+=len(Q)
    o=dict(r);w=[np.concatenate([a,np.array(l).reshape(-1,a.shape[1])]) if l else a for a,l in zip(W,new)]
    for k,x in zip(keys,w): o[k]=(np.clip(np.round(x),0,255).astype(np.uint8) if k in('col','night') else x.astype(np.float32))
    o['uv']=[x.astype(np.float32) for x in w[len(keys):]];o['tri']=np.concatenate([T[~hit],np.array(tri,int).reshape(-1,3)]);o['tm']=np.concatenate([np.asarray(r['tm'])[~hit],np.array(tm,int)]);return o
def taken(q):
    """what of the street is not there up aloft: the room behind the doorway's plane, and what it has beyond that plane to the left and right"""
    import numpy as np
    lo,hi=np.array(q['lo'],float)-.12,np.array(q['hi'],float)+.12;o=[(lo,np.array([hi[0],-.6,hi[2]])),(np.array([lo[0],-.62,lo[2]]),np.array([hi[0],-.06,.12])),      # the frames of shop windows stay, they are up to 0.6 m deep: from inside one does not see their backs
       (np.array([-q['half']-.05,-1.2,-.02]),np.array([q['half']+.05,.25,q['high']+.02]))]
    if q['hi'][1]>.5:
        if lo[0]<-WIDE: o.append((np.array([lo[0],-.06,lo[2]]),np.array([-WIDE,hi[1],hi[2]])))
        if hi[0]>WIDE: o.append((np.array([WIDE,-.06,lo[2]]),hi))
    return o
def _make(a):
    """the cut models of one texture file, with a texture file of their own"""
    import whole,mesh,interiors as I
    x,L=a;d=whole.data();g=whole.Img(whole.G+'models/gta3.img');by={n:(m,[(np_(A),np_(at),bx) for A,at,bx in [c]][0]) for n,m,c in L};whole.B,whole.OUT=I.IN,I.IN+'out/';flat=json.load(open(whole.W+'whole/flat.json')) if os.path.exists(whole.W+'whole/flat.json') else {}
    whole._flat={n:flat[m] for n,(m,_) in by.items() if m in flat};black=whole.black()
    class One:
        d={**{n+'.dff':1 for n in by},'st_'+x+'.txd':1}
        def get(s,n): return n
    whole._g=One();dff_,txd_=whole.clump,whole.txd
    def parts(n):
        m,(A,at,bx)=by[n[:-4]];o=[]
        for nm,F,r in dff_(g.get(m+'.dff')):
            if nm.endswith('_dam') or nm.endswith('_vlo'): continue
            if m in black: r=whole.dark_room(r,black[m])
            r=clip(r,A,at,bx) or r
            if len(r['tri']): o.append((nm,whole.np.eye(4),r))
        return o
    def textures(n):
        o={};y=x
        while y:
            if y+'.txd' in g.d:
                for k,v in txd_(g.get(y+'.txd')).items(): o.setdefault(k,v)
            y=d['par'].get(y)
        return o
    whole.clump,whole.txd=parts,textures
    try: return whole.group(('st_'+x,sorted(by),{},set()))
    except Exception as e: return (x,'FAILED',repr(e)[-300:],1)
    finally: whole.clump,whole.txd=dff_,txd_
def np_(a):
    import numpy as np
    return np.array(a,float)
def step_street(n=5):
    """after interiors.py world: the copies of all rooms that stand aloft"""
    import whole,interiors as I,doors,numpy as np,collections,time,glob
    from multiprocessing import Pool
    from whole import maps,lights,Kit,W,key64,joaat,turn,OFF
    d=whole.data();D,P=d['D'],d['P'];box,dicts=whole.made();wd=json.load(open(W+'whole/world.json'));DO=json.load(open(I.IN+'doors.json'));g=whole.Img(whole.G+'models/gta3.img')
    ti=W+'whole/out/';T_={'types-am_beach.bin':W+'vi/types-am_beach.bin'};classes=lights.classes_of(Kit('lt_s',T_),list(T_));L=whole.lamps(g,{D[P[k][0]][0] for k in d['near']})
    up=[(i,q) for i,q in enumerate(DO) if q.get('up')];cuts=collections.defaultdict(list);E={};row={}
    near=[k for k in d['near'] if D[P[k][0]][0] in box];xy=np.array([P[k][2:4] for k in near]);rad=np.array([max(math.dist((0,0,0),box[D[P[k][0]][0]][e]) for e in(0,1)) for k in near])
    for i,q in up:
        Q,z=doors.frame(q);bx=taken(q);es=[]
        for j in np.nonzero(np.hypot(xy[:,0]-z[0],xy[:,1]-z[1])<AROUND+rad)[0]:
            k=near[j];p=P[k];m=D[p[0]][0]
            if doors.closed(m,p) or D[p[0]][4]: continue         # things with hours stay below for now
            lo,hi=map(np.array,box[m]);M=turn(p[5:9]);v=(np.array([[(lo,hi)[b>>c&1][c] for c in range(3)] for b in range(8)])@M.T+np.array(p[2:5])-z)@Q.T
            if np.hypot(*np.maximum(np.maximum(v.min(0)[:2],-v.max(0)[:2]),0))>AROUND: continue
            nm=m;A=Q@M;at=Q@(np.array(p[2:5])-z);bo=box[m]
            if any(((v.min(0)<b)&(v.max(0)>a)).all() for a,b in bx):
                hit=False
                for f,_,r in whole.clump(g.get(m+'.dff')):
                    if not f.endswith(('_dam','_vlo')) and clip(r,A,at,bx) is not None: hit=True
                if hit: nm='st%d_%d_%s'%(i,k,m);cuts[D[p[0]][1]].append((nm,m,(A.tolist(),at.tolist(),[(a.tolist(),b.tolist()) for a,b in bx])));row[nm]=p[0]
            es.append((nm,k))
        E[i]=es;print('door',i,q['room'],len(es),'pieces,',sum(a[:2]=='st' and a not in box for a,_ in es),'cut, height',q['up'],flush=True)
    for f in glob.glob(I.IN+'done/st_*.json'): os.remove(f)
    with Pool(int(n)) as pool:
        for r in pool.imap_unordered(_make,sorted(cuts.items())):
            if r and (r[2] or r[3]): print('  ',str(r)[:300],flush=True)
    new,own={},set()
    for f in glob.glob(I.IN+'done/st_*.json'):
        r=json.load(open(f));new.update(r['box'])
        if r['dictionary']: own.add(os.path.basename(f)[:-5])
    I2={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};df=[]
    for m,(lo,hi) in sorted(new.items()):
        i=row[m];n_='sa_'+m;x='st_'+D[i][1];df.append(dict(name=n_,texture_dictionary='0x%016X'%key64(whole.dic(x) if x in own else whole.NEUTRAL),lodDist=SEEN,hdTextureDist=60.,flags=maps.TYPE_FLAGS|(0x10000 if D[i][3]&whole.TWO_SIDED else 0),specialAttribute=0,bbMin=lo,bbMax=hi,bsCentre=[(u+v)/2 for u,v in zip(lo,hi)],bsRadius=math.dist(lo,hi)/2,physicsDictionary='0x%08X'%joaat(n_),assetType=maps.DRAWABLE))
    b=open(maps._types(Kit('types_st',I2),'sa_types_aloft.ityp',df),'rb').read();open(I.IN+'out/sa_types_aloft.ityp.stored.rsc','wb').write(b)
    w=json.load(open(I.IN+'world.json'));need=[t for t in wd['types'] if t!='sa_types_wires.ityp']+['sa_types_aloft.ityp'];w['types']=[t for t in w['types'] if t!='sa_types_aloft.ityp']+['sa_types_aloft.ityp']
    w['models']=sorted({m for m in w['models'] if not m.startswith('st')}|set(new));w['dicts']=sorted({x for x in w['dicts'] if not x.startswith('st_')}|own);w['maps']={k:v for k,v in w['maps'].items() if not k.startswith('sa_st_')};BR=set(wd.get('breaks',()))
    for i,q in up:
        nm='sa_st_%d'%i;es=[];on=[]
        for m,k in E[i]:
            p=P[k];o=D[p[0]][0];mm=m if m in new or m==o else o;lo,hi=new.get(mm) or box[mm];n_='sa_'+mm;dist=min(max(whole.LEAST,D[p[0]][2]*whole.SCALE),SEEN)
            if o in L: on.append([len(es),joaat(n_),None,0,(0.,0.,0.),L[o]]) if mm==o else None
            es.append(dict(archetype_word='0x%016X'%key64(n_),archetype_name32='0x%08X'%joaat(n_),position=(np.array(p[2:5])+OFF+[0,0,q['up']]).tolist(),rotation=list(p[5:9]),scaleXY=1.,scaleZ=1.,lodDist=dist,lodLevel='ORPHANHD',flags=whole.breaks.PLACE if mm in BR else 0,tintValue=0,archetype_lodDist=max(whole.LEAST,D[p[0]][2]*whole.SCALE) if mm==o else SEEN,bbMin=lo,bbMax=hi))
            if on and on[-1][0]==len(es)-1: on[-1][2]=es[-1]['position']
        j=Kit('m_'+nm,I2);base=dict(name=nm,flags=0,contentFlags=maps.NEAR_MAP);inner,outer=maps._build(j,'alone',dict(base,entities=es));c=[(u+v)/2 for u,v in zip(*outer)];h=max((v-u)/2 for u,v in zip(*outer))+SEEN+q['up']+30     # the street below lies in it: the copy is there before one goes in
        maps._build(j,'out',dict(base,entities=es,entitiesExtents=inner,streamingExtents=[[u-h for u in c],[u+h for u in c]]));b=open(j.folder+'/out/%s.stored.rsc'%nm,'rb').read()
        if on: b=lights.hang(b,[tuple(x) for x in on],1.,classes)
        open(I.IN+'out/'+nm+'.stored.rsc','wb').write(b);w['maps'][nm]=len(es);w['needs'][nm]=need
    json.dump(w,open(I.IN+'world.json','w'));print(len(up),'streets,',len(new),'cut models,',len(own),'texture files')
if __name__=='__main__': sys.path.insert(0,'D:/SADLC/tools');A_=sys.argv[2:];S_=sys.argv[1];sys.argv=['x'];import aloft;getattr(aloft,'step_'+S_)(*A_)
