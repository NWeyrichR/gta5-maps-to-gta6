"""neons.py [model ...]: San Andreas' running lights of the casinos (and of three hotels of Sunset) run, the way VI's own running lights do: the picture shines by itself (VI's shining material F119F925)
and a clip dictionary the type names moves it (track shaderSlideU / shaderSlideV; its number is a channel, 0 to 3, its value turns of the picture; a material listens to the channel its value 98C98378 names, -1 = none).
SA keeps the movement in the model (a dictionary of picture movements before the clump, chunk 2B; a material names its own in plugin 135): keys of (time, turn, scale u v, skew, slide u v), straight between them.
VI's moulds: the clip of a neon (ds01b_apt_1_clip: one animation). Results as signs.py: models and dictionaries sa_light_NN_clip (a name as long as the mould's: its length is kept elsewhere) in whole/out, whole/neons.json {model: dictionary}."""
import sys,json,os,re,struct,shutil,subprocess
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
import numpy as np
B_='D:/SADLC/work/whole/';O_=B_+'out/';CLIP='D:/SADLC/work/vi/neon-clip.bin';MAKER='D:/VDLC/clipmake/clipmake-1.exe';RATE=30;STRENGTH=6.;FLAGS=0x80480
from dff import chunks
import mesh
def moves(b):
    """{name: (length, [(time, u, v)])} of a model file"""
    o={}
    for t,p,q in chunks(b,0,len(b)):
        if t!=0x2B: continue
        for t2,p2,q2 in chunks(b,p,q):
            if t2!=0x1B: continue
            v,ty,n,fl,T=struct.unpack_from('<IIIIf',b,p2);name=b[p2+24:p2+56].split(b'\0')[0].decode('latin1');at=p2+20+4+32+32
            K=[struct.unpack_from('<7f',b,at+32*i) for i in range(n)];u,v=(-1. if K[-1][i]<0 else 1. for i in(2,3));o[name]=(T,[(k[0],u*k[5],v*k[6]) for k in K])      # a picture turned over (scale -1: the fall of Las Venturas) runs the other way
    return o
def named(b):
    """per geometry (as they stand) the movement each material names, or None"""
    out=[]
    def materials(p,q):
        r=[]
        for t,a,z in chunks(b,p,q):
            if t==7:
                m=None
                for t2,a2,z2 in chunks(b,a,z):
                    if t2!=3: continue
                    for t3,a3,z3 in chunks(b,a2,z2):
                        if t3!=0x135: continue
                        s=b[a3:z3];i=re.search(rb'[ -~]{3,}',s);m=i.group().decode('latin1') if i else None
                r.append(m)
        return r
    def walk(p,q,d=0):
        for t,a,z in chunks(b,p,q):
            if t==8: out.append(materials(a,z))
            elif t in(0x10,0x1A,0x0F): walk(a,z)
    walk(0,len(b));return out
def slide(K,T,t):
    t=t%T if t<T else T
    for a,c in zip(K,K[1:]):
        if a[0]<=t<=c[0] and c[0]>a[0]:
            s=(t-a[0])/(c[0]-a[0]);return a[1]+s*(c[1]-a[1]),a[2]+s*(c[2]-a[2])
    return K[-1][1:]
# how many lamps stand behind each other in a picture. SA slides 2 to 6 pictures a second; VI mixes several frames into one (its smoothing), so that is only a streak:
# the light goes on from lamp to lamp instead, as on a real sign, HOLD frames on each. A picture that isn't here (writing) slides as in SA
LAMPS=dict(sa_neon01_lawn=4,sa_neon02_lawn=5,sa_neon05_lawn=6,sa_neon04_lawn=6,sa_casinolights6lit3_256=5,sa_casinolights1b_128n=4,sa_casinolit2_128=6,sa_vgs_casino_neon=4);HOLD=9
def jump(K,T,n):
    """the movement in steps: (length, function of the frame -> u, v)"""
    du,dv=(np.sign(K[-1][k]-K[0][k]) if abs(K[-1][k]-K[0][k])>1e-3 else 0. for k in (1,2));return n*HOLD/RATE,lambda f:(du*(f//HOLD)/n,dv*(f//HOLD)/n)
def clip(name,label,tr,out,tmp):
    """tr: [(channel, length, keys, lamps or None)]"""
    import math
    steps=[x[3] for x in tr if x[3]];assert not steps or len(steps)==len(tr),tr;T=math.lcm(*steps)*HOLD/RATE if steps else max(x[1] for x in tr);n=int(round(T*RATE))+1;L=[]
    for s,t,K,N in tr:
        V=np.array([jump(K,t,N)[1](f) if N else slide(K,t,T if f==n-1 else f/RATE) for f in range(n)],float)
        for i,w in enumerate(('shaderSlideU','shaderSlideV')):
            if np.ptp(V[:,i])>1e-3: L.append(dict(bone=s,track=w,values=[[float(x)] for x in V[:,i]]))
    json.dump(dict(dictionary=label,animation=0,frames=n,clips=['pack:/%s.clip'%name],tracks=L),open(tmp+'.json','w'));r=subprocess.run([MAKER,CLIP,tmp+'.json',tmp+'.bin'],capture_output=True,text=True);assert r.returncode==0,r.stderr[-900:]
    from v2vi import vi_body
    open(out,'wb').write(vi_body.stored([open(tmp+'.bin','rb').read()]));return n,len(L)
def built():
    f=B_+'neons.json';return {m:l for m,l in json.load(open(f)).items() if os.path.exists(O_+l+'.stored.rsc')} if os.path.exists(f) else {}
CHANNEL=0x98C98378
WATER=dict(sfw_waterfall=(mesh.OPAQUE,1),vegaswaterfall02=(mesh.OPAQUE,1))      # falling water slides the same way, in VI's see-through material
def listen():
    """v2vi writes only the values of its own table: let it write the channel too"""
    from v2vi import slots
    if getattr(slots.Map,'listens',0): return
    old=slots.Map.make
    def make(self,materials):
        materials=list(materials);r=old(self,materials)
        for i,(_,m) in enumerate(materials):
            v=m.get('extras',{}).get('rage',{}).get('parameters',{}).get('0x%08X'%CHANNEL)
            if v: self._constant(slots.HOST_SHADERS+i,CHANNEL,(v[0][0],))
        return r
    slots.Map.make=make;slots.Map.listens=1
def main(only):
    listen()
    import whole,mesh,collections
    from whole import Img,G,OUT,B,W,ND,NEUTRAL,Kit,models,clean,txd,clump
    d=whole.data();D=d['D'];g=Img(G+'models/gta3.img');c=collections.Counter(p[0] for p in d['P']);L={};n=0
    for i,v in sorted(D.items(),key=lambda q:(q[1][0] in WATER,q[0])):
        m,x=v[0],v[1]
        if not c[i] or m+'.dff' not in g.d: continue
        b=g.get(m+'.dff')
        if struct.unpack_from('<I',b,0)[0]!=0x2B: continue
        label='sa_light_%02d_clip'%n;n+=1;L[m]=label
        if only and m not in only: continue
        mv=moves(b);parts=[(f,F,q) for f,F,q in clump(b) if not re.search(r'_dam$|_vlo$',f)];nm=named(b);run={}
        # the materials with a movement, by picture (one movement for a picture)
        for (f,F,ge),ns in zip(parts,nm):
            for q,k in zip(ge['mats'],ns):
                if k in mv and q['tex']: run[clean(q['tex'])]=mv[k]
        names=set();cut=set();y=x
        while y:
            if y+'.txd' in g.d:
                for t,px in txd(g.get(y+'.txd')).items():
                    t=clean(t)
                    if t in names: continue
                    names.add(t)
                    try:
                        if (mesh.pixels(px)[:,:,3]<250).mean()>.002: cut.add(t)
                    except Exception: pass
            y=d['par'].get(y)
        for _,_,ge in parts:
            for q in ge['mats']:
                if q['tex']: t=clean(q['tex']);q['tex']=t if t in names else 'cayo_neutral_diffuse'
        used=[q['tex'] for _,_,ge in parts for q in ge['mats'] if q['tex']];ways=[];[ways.append(run[t]) for t in used if t in run and run[t] not in ways];assert len(ways)<5;glow={t:(WATER.get(m,STRENGTH),ways.index(run[t]) if t in run else -1) for t in used if t in run or v[4]}
        j=Kit('n_'+m,{'host.bin':W+'vi/host.bin'});f=j.tmp('own.manifest.tsv');open(f,'w',newline='\n').write('name\n'+''.join(t+'\n' for t in sorted(names)))
        I={'host.bin':W+'vi/host.bin',**{'template/'+t[9:-4]:W+'vi/'+t for t in os.listdir(W+'vi') if t.startswith('material-')},'dictionary0.stored.rsc':ND+NEUTRAL+'.stored.rsc','dictionary0.manifest.tsv':f,'dictionary1.stored.rsc':ND+NEUTRAL+'.stored.rsc','dictionary1.manifest.tsv':ND+NEUTRAL+'.manifest.tsv'}
        I={k:os.path.abspath(t) for k,t in I.items()};j._inputs.update(I);j._known|={os.path.normcase(t) for t in I.values()};j.params=models.params(I);mk=models.Maker(j,{},fill=True)
        p=j.tmp('gltf/sa_%s.gltf'%m);mesh.gltf(parts,p,cut-set(glow),'cayo_neutral_white',(),None,glow);out=OUT+'sa_'+m+'.stored.rsc'
        if os.path.exists(out) and not os.path.exists(out+'.still'): shutil.copyfile(out,out+'.still')
        mk.make(p,'sa_'+m,out,None,[])
        # the shaders as written: the host's two, then ours in the order of the materials
        M=[q['extras']['rage']['textures'][0]['texture'] for q in json.load(open(p))['materials']];r=subprocess.run(['D:/VDLC/converter/target/release/openrage-cli.exe','rpf','scan-open',out,'0'],capture_output=True,text=True).stdout;S=[int(a) for a in re.findall(r'geometry \d+  shader (\d+)',r)];E=re.findall(r'shader (\d+)  hash_(\w+)',r)
        tr=[(k,*w,next(LAMPS.get(t) for t in used if t in run and run[t]==w)) for k,w in enumerate(ways)];assert all(dict(E)[str(2+k)]==('F119F925' if m not in WATER else dict(E)[str(2+k)]) for k,t in enumerate(M) if t in run),(E,tr)
        k=clip('sa_'+m,label,tr,OUT+label+'.stored.rsc',j.tmp('clip'));print(m,label,M,'run',[(s,round(t,2),N) for s,t,_,N in tr],'frames, tracks',k,'shaders',E,S,flush=True)
    json.dump(L,open(B+'neons.json','w'))
if __name__=='__main__': a=sys.argv[1:];sys.argv=['x'];main(a)
