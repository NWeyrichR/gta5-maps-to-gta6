"""v_bound.py: GTA V's own collision as GTA VI's static collision files: world space, one .zbn for every 200 m tile, with GTA V's surfaces, marks (stairs, not climbable, see through ...) and kinds.
    python tools/v_bound.py split                     extract/bounds/north.bin + props.bin -> out/vb/split/<a>_<b>.npy (GTA VI coordinates)
    python tools/v_bound.py build a_b [a_b ...]       -> out/vb/zbn/vc2vi_vb_<a>_m<b>.zbn, out/vb/<tile>.box (its box, for the game's list)
The kind of a child is the same number in both games: 3c what bodies and wheels touch, 02 what bullets, cameras and feet touch, 3e both, 80000 plants. Material: surface (16 bits), then as in GTA V
procedural (8), room (5), density (3), marks (16), colour (8): marks start at bit 32."""
import sys,os,re,struct,zlib,math
sys.path[:0]=['D:/VC2VI/pylib','D:/GTAV/tools']
import numpy as np,area
R=os.environ.get('VB','D:/GTAV/out/vb/');T=np.dtype([('v','<f4',(3,3)),('file','<u4'),('cf','<u4'),('mf','<u2'),('mat','u1'),('kind','u1')])
KIND={0x3C:(0x3C,0,0x07D33E40,0x20),0x3E:(0x3E,0,0x07F33E40,0x20),0x02:(2,0,0x00610000,0),0x80000:(0,0x800,0x03E00A00,0)}
GONE=os.environ.get('VEG_OUT','1')!='0'   # plants that GTA VI's own replace (make_veg.py) bring their own collision
import make_veg,make_props
def rule(n):   # rocks of a list are not solid in the game: GTA V's collision stays under GTA VI's rock. Fences, bins ... (make_props.py, PROPS=1) are entities with their own physics
    r=make_veg.rule(n); return bool(r and r[1] and r[0]!='rock' and not n.startswith('prop_rock')) or os.environ.get('PROPS')=='1' and make_props.gone(n)
def interiors():   # name -> [(place, turn matrix)], from interiors.py
    I={}
    for l in open('D:/GTAV/out/interiors.txt'):
        n,*f=l.split();x,y,z,i,j,k,w=map(float,f);I.setdefault(n,[]).append(((x,y,z),np.array([[1-2*(j*j+k*k),2*(i*j-k*w),2*(i*k+j*w)],[2*(i*j+k*w),1-2*(i*i+k*k),2*(j*k-i*w)],[2*(i*k-j*w),2*(j*k+i*w),1-2*(i*i+j*j)]])))
    return I
def split():
    I=interiors()
    W=os.environ.get('SPLIT',R+'split')+'/';raw=R+'split_raw/';os.makedirs(W,exist_ok=True);os.makedirs(raw,exist_ok=True)   # the parts wait on the disk: all of a city at once does not fit in the memory
    for n in os.listdir(raw):
        if n.endswith('.raw'): os.remove(raw+n)
    maps={l.strip().split('.')[0] for l in open('D:/GTAV/extract/props/maps.txt') if l.strip()};first={m.split('_')[0] for m in maps};out=set()
    for src in ('north','props'):
        f=f'D:/GTAV/extract/bounds/{src}.bin'
        if not os.path.exists(f): print('no',src);continue
        N=[l.split()[0] for l in open(f+'.txt')];use=np.array([src=='props' and not (GONE and rule(re.sub(r'@.*','',n))) or src!='props' and (not n.startswith('ma@') and re.sub(r'^hi@','',n).split('_')[0].split('.')[0] in first) for n in N]);d=np.memmap(f,dtype=T,mode='r');kept=0
        stem=[re.sub(r'^(hi|ma)@','',re.sub(r'\.ybn$','',n)).lower() for n in N];room=np.array([src!='props' and s in I for s in stem]);use|=np.array([r and not n.startswith('ma@') for r,n in zip(room,N)])
        if src!='props':   # an interior's file is in its own coordinates, round 0 0 0: one that stands nowhere here (other versions, the online game's) would lie in the middle of the map as unseen walls
            lo=np.full((len(N),3),1e9);hi=-lo
            for i in range(0,len(d),2000000): c=np.array(d[i:i+2000000]);np.minimum.at(lo,c['file'],c['v'].min(1));np.maximum.at(hi,c['file'],c['v'].max(1))
            own=(lo[:,:2]<0).all(1)&(hi[:,:2]>0).all(1)&(np.abs(lo[:,:2]+hi[:,:2])<150).all(1)&(lo[:,2]<1)&(hi[:,2]<25)&(lo[:,2]>-60)
            print('interiors placed',sorted({s for s,k in zip(stem,room) if k}));print('own coordinates and placed nowhere, left out',[n for n,o,k,u in zip(N,own,room,use) if o and not k and u]);use&=~(own&~room)
        for i in range(0,len(d),2000000):
            c=np.array(d[i:i+2000000]);c=c[use[c['file']]];k=room[c['file']];more=[c[~k]]
            for g in np.unique(c['file'][k]):
                for at,turn in I[stem[g]]: e=c[c['file']==g].copy();e['v']=(e['v'].astype('f8')@turn.T+at).astype('f4');more.append(e)
            c=np.concatenate(more);v=c['v'].reshape(-1,3).astype('f8');t=np.clip((v[:,1]-area.R0)/(area.R1-area.R0),0,1);v[:,2]+=area.DZ*t*t*(3-2*t)-area.DROP;v[:,0]+=2400;v[:,1]+=150;c['v']=v.reshape(-1,3,3);kept+=len(c)
            m=c['v'].mean(1);a=np.floor((m[:,0]+800)/200).astype(int);b=np.floor((m[:,1]-9350)/200).astype(int);k=a*1000+(-b);o=np.argsort(k,kind='stable');k=k[o];c=c[o];cut=np.flatnonzero(np.diff(k))+1
            for ks,part in zip(np.split(k,cut),np.split(c,cut)):
                if len(ks):
                    q=(int(ks[0])//1000,-(int(ks[0])%1000));out.add(q)
                    with open(f'{raw}{q[0]}_{q[1]}.raw','ab') as h: h.write(part.tobytes())
        print(src,len(d),'triangles, kept',kept,flush=True)
    for a,b in sorted(out): n=f'{raw}{a}_{b}.raw';np.save(f'{W}{a}_{b}.npy',np.fromfile(n,dtype=T));os.remove(n)
    print(len(out),'tiles')
def build(tile):
    import ny_bound as nb,zdr
    from surfaces import SURF
    a,b=map(int,tile.split('_'));d=np.load(f'{R}split/{tile}.npy');d=d[(d['cf']&0x8000000)==0]   # GTA V's rivers and canals have a sheet of collision at the water's height (bit 27); here the water table does that, and people would walk on it
    q=np.round(d['v'],3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);d,q=d[(n**2).sum(1)>1e-9],q[(n**2).sum(1)>1e-9]
    cf=d['cf']&0xFF;big=np.where(d['cf']&0x80000,0x80000,np.where((cf&0x3E)==2,2,np.where((cf&2)==0,np.where(cf&0x3C,0x3C,0x3E),0x3E)))
    # grass, agave, weeds: GTA V gives them no kind at all (the type of the object decides there); without this they are walls. No piece of the ground has a leaf surface without a kind
    from surfaces import V;leaf=np.array([any(k in x for k in ('BUSHES','LEAVES','TWIGS')) for x in V]+[False]*(256-len(V)));big=np.where(leaf[d['mat']]&((d['cf']&0x8003e)==0),0x80000,big)
    key=np.concatenate([q.reshape(len(q),9),big[:,None],d['mat'][:,None]],1);_,u=np.unique(key,axis=0,return_index=True);u.sort();dup=len(q)-len(u);d,q,big=d[u],q[u],big[u]
    S=np.array(SURF+[SURF[0]]*(256-len(SURF)),dtype='u8');mat=S[d['mat']]|(d['mf'].astype('u8')<<np.uint64(32));cap=max(9000,math.ceil(len(q)/9))
    def halves(t): c=q[t].mean(1);ax=int(np.ptp(c[:,0])<np.ptp(c[:,1]));o=t[np.argsort(c[:,ax],kind='stable')];return [o[:len(o)//2],o[len(o)//2:]]
    while True:   # at most 16 children of at most 65535 triangles and points
        done=[]
        for k in KIND:
            ix=np.flatnonzero(big==k);todo=[ix] if len(ix) else []
            while todo:
                t=todo.pop()
                if len(t)>min(cap,64000): todo+=halves(t)
                else: done.append((k,t))
        if len(done)<=16 or cap>64000: break
        cap=int(cap*1.3)
    P,F,M=[],[],[]
    for k,t in done:
        vs,inv=np.unique(q[t].reshape(-1,3),axis=0,return_inverse=True);assert len(vs)<65535,(tile,len(vs));P.append((vs.astype(float).tolist(),[tuple(x) for x in inv.reshape(-1,3).tolist()]));F.append(KIND[k]);M.append(mat[t].tolist())
    if not 1<=len(P)<=16: print(tile,'has',len(P),'children, left out');return
    raw=nb.write(P,F,M);g=zdr.rsc8_loose(47,raw,b'');raw=zlib.decompress(g[16:],-15);z=zlib.compressobj(0,zlib.DEFLATED,-15);g=g[:16]+z.compress(raw)+z.flush();o=f'{R}zbn/vc2vi_vb_{a}_m{-b}.zbn';os.makedirs(R+'zbn',exist_ok=True);open(o+'.tmp','wb').write(g);os.replace(o+'.tmp',o)
    lo,hi=q.reshape(-1,3).min(0),q.reshape(-1,3).max(0);open(f'{R}{tile}.box','w').write(' '.join(f'{x:.2f}' for x in (*lo,*hi)));print(tile,len(q),'triangles',dup,'double',len(P),'children',len(g)>>10,'KB stairs',int((d['mf']&1).sum()),flush=True)
if __name__=='__main__': split() if sys.argv[1]=='split' else [build(t) for t in sys.argv[2:]]
