"""build.py <pack> <centre x> <centre y> <radius> <dx> <dy> <dz> [jobs]: one piece of San Andreas as a GTA VI DLC pack.
dx,dy,dz: what is added to San Andreas' coordinates. Result: D:/SADLC/out/<pack>.rpf"""
import sys,os,json,shutil,collections,hashlib,re,time,math
sys.path.insert(0,'D:/SADLC/tools')
from kit import *;import kit
from sa import *
from dff import *
import mesh
from v2vi import models,maps,pack,vi_body,collision
from v2vi.names import key64,joaat
from concurrent.futures import ThreadPoolExecutor
NAME,CX,CY,R,DX,DY,DZ=sys.argv[1],*map(float,sys.argv[2:8]);JOBS=int(sys.argv[8]) if len(sys.argv)>8 else 6
B=W+NAME+'/';t0=time.time();say=lambda *a: print('%5.0f s'%(time.time()-t0),*a,flush=True)
NEUTRAL='sa_neutral';DICT=NAME+'_tex'
def neutral():
    """v2vi's small dictionary: flat normal, matte, no tint ... and copies of the textures the model host needs"""
    p=W+'neutral/'
    if os.path.exists(p+'done'): return p
    j=Kit('neutral',{'vi/'+f[8:-4].upper().replace('0X','0x'):W+'vi/'+f for f in os.listdir(W+'vi') if f.startswith('texture-')})
    from v2vi import dictionary_file as df
    rows=[(r['name'],df.flat(j,r['value']) if r['from']=='colour' else W+'vi/texture-'+r['value'][2:].lower()+'.png',r['format']) for r in tables.read_file(T+'textures/neutral-dictionaries.tsv') if r['dictionary']=='cayo_slice1_neutral']
    df.write(j,NEUTRAL,rows,len(rows),'openrage');os.makedirs(p,exist_ok=True)
    for e in('.stored.rsc','.manifest.tsv'): shutil.copyfile(j.folder+'/out/'+NEUTRAL+e,p+NEUTRAL+e)
    open(p+'done','w').close();return p
def main():
    if os.path.isdir(B): shutil.rmtree(B)
    for d in('png','gltf','out'): os.makedirs(B+d)
    ide,ipl=lists();g=Img(G+'models/gta3.img');D,par=defs(ide)
    P=places(ipl,g,D);lod={p[9] for p in P if p[9]>=0}
    O=[p for k,p in enumerate(P) if p[1]&0xFF==0 and p[0] in D and k not in lod and not D[p[0]][0].startswith('lod') and D[p[0]][4] is None and math.hypot(p[2]-CX,p[3]-CY)<R]
    use=sorted({p[0] for p in O});say(len(O),'objects,',len(use),'models')
    C={}
    for n in g.d:
        if n.endswith('.col'):
            for c in cols(g.get(n)): C[c[0]]=c
    # textures
    TX={};seen={};names={};lst=[];cut=set();lost=collections.Counter()
    def chain(x):
        while x:
            if x not in TX: TX[x]=txd(g.get(x+'.txd')) if x+'.txd' in g.d else {}
            yield TX[x];x=par.get(x)
    def texture(x,t):
        k=(x,t)
        if k in names: return names[k]
        v=next((d[t] for d in chain(x) if t in d),None)
        if v is None: lost[t]+=1;names[k]='cayo_neutral_diffuse';return names[k]
        px=mesh.pixels(v);h=hashlib.sha1(px.tobytes()+struct.pack('<I',px.shape[0])).hexdigest()
        if h not in seen:
            n='sa_'+re.sub(r'[^a-z0-9_]','_',t);
            if n in seen.values(): n+='_'+h[:4]
            seen[h]=n;p=B+'png/%s.png'%n;mesh.png(p,px.shape[1],px.shape[0],px.tobytes());low=(px[:,:,3]<250).mean()
            if low>.002: cut.add(n)
            lst.append((n,p,'bc3' if low>.002 else 'bc1'))
        names[k]=seen[h];return seen[h]
    made={};bad={}
    for i in use:
        m,x,dist,fl,_,_=D[i];n='sa_'+m
        if m+'.dff' not in g.d: bad[m]='no dff';continue
        try:
            q=[a for a in clump(g.get(m+'.dff')) if not re.search(r'_dam$|_vlo$',a[0])]
            for _,_,ge in q:
                for a in ge['mats']:
                    if a['tex']: a['tex']=texture(x,a['tex'])
            b=mesh.gltf(q,B+'gltf/%s.gltf'%n,cut,'cayo_neutral_white')
            if b is None: bad[m]='no faces';continue
            lo,hi=b;flat=hi-lo<.02;lo=np.where(flat,lo-.02,lo);hi=np.where(flat,hi+.02,hi)
            made[i]=(n,lo.tolist(),hi.tolist(),dist)
        except Exception as e: bad[m]=repr(e)[:90]
    say(len(made),'meshes,',len(lst),'textures,',len(cut),'with holes; left out',bad,'textures not found',dict(lost))
    nd=neutral();j=Kit(NAME+'-tex')
    from v2vi import dictionary_file as df
    df.write(j,DICT,lst,len(lst),'openrage')
    for e in('.stored.rsc','.manifest.tsv'): shutil.copyfile(j.folder+'/out/'+DICT+e,B+'out/'+DICT+e)
    say('dictionary',os.path.getsize(B+'out/'+DICT+'.stored.rsc')>>10,'KB')
    # models
    I={'host.bin':W+'vi/host.bin',**{'template/'+f[9:-4]:W+'vi/'+f for f in os.listdir(W+'vi') if f.startswith('material-')}}
    for k,(p,n) in enumerate(((B+'out/',DICT),(nd,NEUTRAL))):
        for e in('stored.rsc','manifest.tsv'): I['dictionary%d.%s'%(k,e)]=p+n+'.'+e
    j=Kit(NAME+'-models',I);j.params=models.params(I);mk=models.Maker(j,{});fail={}
    def one(i):
        n=made[i][0]
        try: mk.make(B+'gltf/%s.gltf'%n,n,B+'out/%s.stored.rsc'%n)
        except Exception as e: fail[i]=str(e)[-200:]
    with ThreadPoolExecutor(JOBS) as ex: list(ex.map(one,made))
    say('models made',len(made)-len(fail),'failed',{made[i][0]:e for i,e in list(fail.items())[:4]})
    for i in fail: del made[i]
    # collision, in world coordinates, as one file of its own
    V=[];F=[];PR=[];nv=0
    for p in O:
        c=C.get(D[p[0]][0])
        if c is None or p[0] not in made: continue
        x,y,z,w=-p[5],-p[6],-p[7],p[8]
        M=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
        at=lambda v: np.asarray(v,float).reshape(-1,3)@M.T+np.array(p[2:5])+[DX,DY,DZ]
        if len(c[6]): V.append(at(c[5]));F.append(np.asarray(c[6])+nv);nv+=len(c[5])
        for lo,hi,_ in c[4]:
            q=np.array([[(lo,hi)[a>>k&1][k] for k in range(3)] for a in range(8)],float);V.append(at(q));e=nv;nv+=8
            F.append(np.array([[0,2,1],[1,2,3],[4,5,6],[5,7,6],[0,1,4],[1,5,4],[2,6,3],[3,6,7],[0,4,2],[2,4,6],[1,3,5],[3,7,5]])+e)
        for ce,r,_ in c[3]: V.append(at([ce]));PR.append(dict(kind='sphere',vertices=[nv],radius=float(r),material=0));nv+=1
    V=np.concatenate(V);F=np.concatenate(F);A=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1);F=F[A>1e-6]
    j=Kit(NAME+'-col',{'template':W+'vi/bound-template.bin'});start=collision.store(j,'start',collision.template(vi_body.read(W+'vi/bound-template.bin')))
    json.dump(dict(vertices=V.tolist(),triangles=F.tolist(),materials=['v:0'],triangle_materials=[0]*len(F),primitives=PR),open(B+'col.json','w'));COL=NAME+'_col'
    open(B+'mat.tsv','w',newline='\n').write('v:0\t0x%X\n'%collision.SURFACE)
    j.tool('openrage',['rpf','scan-bound-mesh',start,'0','--mesh',B+'col.json','--out',B+'out/%s.stored.rsc'%COL,'--materials',B+'mat.tsv','--primitive-extent','128'])
    say('collision',len(F),'triangles,',len(PR),'balls')
    # types and the map
    I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};j=Kit(NAME+'-map',I);TY=NAME+'.ityp';MP=NAME+'_hd'
    draw=lambda d: max(120.,d*2.5)
    df_=[dict(name=n,texture_dictionary='0x%016X'%key64(DICT),lodDist=draw(d),hdTextureDist=60.,flags=maps.TYPE_FLAGS,specialAttribute=0,bbMin=lo,bbMax=hi,bsCentre=[(a+b)/2 for a,b in zip(lo,hi)],
        bsRadius=math.dist(lo,hi)/2,physicsDictionary='0x%08X'%joaat(n),assetType=maps.DRAWABLE) for n,lo,hi,d in made.values()]
    shutil.copyfile(maps._types(j,TY,df_),B+'out/%s.stored.rsc'%TY)
    ent=[]
    for p in O:
        if p[0] not in made: continue
        n,lo,hi,d=made[p[0]]
        ent.append(dict(archetype_word='0x%016X'%key64(n),archetype_name32='0x%08X'%joaat(n),position=[p[2]+DX,p[3]+DY,p[4]+DZ],rotation=list(p[5:9]),scaleXY=1.,scaleZ=1.,lodDist=draw(d),lodLevel='ORPHANHD',flags=0,tintValue=0,archetype_lodDist=draw(d),bbMin=lo,bbMax=hi))
    base=dict(name=MP,flags=0,contentFlags=maps.NEAR_MAP);inner,outer=maps._build(j,'alone',dict(base,entities=ent))
    c=[(a+b)/2 for a,b in zip(*outer)];h=max(max((b-a)/2 for a,b in zip(*outer)),max(math.dist(e['position'][:2],c[:2])+e['lodDist']+20 for e in ent))
    outer=[[c[0]-h,c[1]-h,c[2]-h],[c[0]+h,c[1]+h,c[2]+h]]
    maps._build(j,'out',dict(base,entities=ent,entitiesExtents=inner,streamingExtents=outer));shutil.copyfile(j.folder+'/out/%s.stored.rsc'%MP,B+'out/%s.stored.rsc'%MP)
    say('map',len(ent),'objects, box',[[round(x) for x in y] for y in inner])
    # the pack
    shutil.copyfile(nd+NEUTRAL+'.stored.rsc',B+'out/%s.stored.rsc'%NEUTRAL)
    rows=[(n,k) for n,k in [(m[0],pack.MODEL) for m in made.values()]+[(DICT,pack.TEXTURES),(NEUTRAL,pack.TEXTURES),(COL,pack.COLLISION),(MP,pack.MAP),(TY,pack.TYPES)]]
    rows=[dict(key='0x%016x'%key64(n),name=n,type='0x%02X'%k,types='0x%08X'%joaat(TY) if k==pack.MAP else '',body=n) for n,k in rows];rows.sort(key=lambda r:r['key'])
    j=Kit(NAME+'-pack',{'seed':W+'vi/record-schema.bin',**{r['name']:B+'out/%s.stored.rsc'%r['name'] for r in rows}});x=pack.Archive(j,j.input('seed'))
    near=[r for r in rows if r['type']=='0x49'];x.add(near)
    for k in pack.SEED_FIRST: x.do('remove','--entry',k)
    x.do('drop-column','--entry',pack.SEED_COLUMN[0],'--column',pack.SEED_COLUMN[1])
    for k in pack.SEED_LAST: x.do('remove','--entry',k)
    x.records(near);x.add([r for r in rows if r['type']!='0x49']);x.do('defrag')
    with open(x.now,'r+b') as f: f.seek(16);f.write(bytes(8))                   # 0 here = a package of ours, for the plugin's check
    top=j.tmp('top/x')[:-2]
    for n,f in {'setup2.xml':'setup2.xml','content.xml':'content.xml','changesets/ccs_%s.meta'%NAME:'changeset.meta'}.items():
        s=open(T+'pack/'+f,encoding='utf-8').read().replace('mapport_cayo',NAME);p=j.tmp('top/'+n);open(p,'w',encoding='utf-8',newline='\n').write(s)
    os.replace(x.now,j.tmp('top/levels/americas/props/%s_metadata'%NAME))
    from v2vi import chain as ch
    open(B+'chain','wb').write(ch.body([(DICT,NEUTRAL)]))
    x=pack.Archive(j,j.input('seed'));x.now=top;x.do('build','--key-from',j.input('seed'));x.do('add','--name','data/%s_txdchain'%NAME,'--with',B+'chain','--class',pack.DATA_FILE);x.do('defrag')
    shutil.copyfile(x.now,'D:/SADLC/out/%s.rpf'%NAME);say('pack',os.path.getsize('D:/SADLC/out/%s.rpf'%NAME)>>10,'KB')
main()
