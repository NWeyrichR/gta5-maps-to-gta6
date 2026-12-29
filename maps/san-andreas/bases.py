"""bases.py : guarded ground. GTA VI knows it by two parts on a script area:
 927A23DF the guard: +8 the zone's id, +0x38 a map {what, guard}: 64 bytes a row, +0 what (2 the guards, 4, 11 the law ...), +0x2C who (relationship group), +0x34 the way they act, +0x38 how far (20 m)
 96AB858F the ground: +8 a list of rules (1C9B2A2C, +0x10 the rule's name in the game's own table), +0x18 the zone's id
trial() lays VI's commonest rules side by side on the old runway in the desert, to ask the game about each (run/trial.py)."""
import struct,sys,pickle,collections,glob
from v2vi import regions,spawner
from v2vi.names import joaat
import law
GUARD,GROUND,RULE,ROWS=0x927A23DF,0x96AB858F,0x1C9B2A2C,0x100;u=law.u
DONOR=law.SHP+'hash_10f099e2b3bdb15b'                                                          # a file of VI's whose class list has all of them
def zones():
    R=[]
    for f in sorted(glob.glob('D:/VDLC/run/zones_?.pickle')): R+=pickle.load(open(f,'rb'))[0]
    return R
def build(owner,areas):
    """areas: (name, middle, half size, guard part 128 bytes, its rows [64 bytes], rules [name])"""
    d=regions.parse(open(DONOR,'rb').read());C=spawner.classes(d);assert all(k in C for k in(GUARD,GROUND,RULE,regions.BOX,regions.NODE))
    root=next(x for k,x in d.blocks if k==regions.SHAPES);K=[regions.BOX,regions.NODE,regions.REFERENCES,GUARD,GROUND,RULE,ROWS,regions.SHAPES];b={k:b'' for k in K};num={k:i+1 for i,k in enumerate(K)};ref=lambda k: len(b[k])<<20|num[k];out=[]
    for n,mid,half,guard,rows,rules in areas:
        zone=regions._id(owner,n);g=bytearray(guard);struct.pack_into('<I',g,8,zone);struct.pack_into('<QHHI',g,0x38,ref(ROWS) if rows else 0,len(rows),len(rows),0)
        for r in rows: r=bytearray(r);struct.pack_into('<QQ',r,0x10,0,0);b[ROWS]+=bytes(r)
        parts=[ref(GUARD)];b[GUARD]+=bytes(g)
        parts.append(ref(GROUND));b[GROUND]+=struct.pack('<8xQHHIII',ref(RULE),len(rules),len(rules),0,zone,0);b[RULE]+=b''.join(struct.pack('<16xII',r,0) for r in rules)
        b[regions.NODE]+=struct.pack('<16xIIQIIQ',joaat(owner+'/'+n),zone,ref(regions.BOX),len(parts),len(parts),ref(regions.REFERENCES)).ljust(0xE0,b'\0')
        b[regions.BOX]+=struct.pack('<16x4f4f',*mid,mid[0],*half,half[0]);b[regions.REFERENCES]+=struct.pack('<%dQ'%len(parts),*parts);out.append((n,mid,half))
    b[regions.SHAPES]=root[:0x10]+struct.pack('<IIQ',len(out),len(out),num[regions.NODE])+root[0x20:0x20+len(root)-0x20]
    d.blocks=[[k,b[k]] for k in K];d.root=num[regions.SHAPES];return regions.build(d),out
def pairs():
    """VI's rules, commonest first: (rules, guard part, its rows, how often)"""
    C=collections.Counter();best={};Z={}
    R=zones()
    for f,i,n,K,Zs,L in R:
        for zi,E,z,_ in Zs: Z[zi]=(z,E)
    for f,i,n,K,Zs,L in R:
        for zi,r,_ in L:
            t=tuple(int(x,16) for x in r);C[t]+=1
            if zi in Z: best.setdefault(t,collections.Counter())[(bytes(Z[zi][0][0x10:0x38]),tuple(Z[zi][1]),Z[zi][0])]+=1
    return [(t,*max(best[t].items(),key=lambda x:x[1])[0][1:],n) for t,n in C.most_common() if t in best and t]
# the bases in San Andreas' numbers, along their fences (a51_extfence*, des_a51infenc, navyfence*): boxes (x0,y0,x1,y1), lowest and highest, how many posts of soldiers, how many cameras
BASES={'area69':([(98,1800,285,1941),(190,1941,390,2081),(285,1800,354,1941)],-60,90,38,11),
 'naval':([(-1545,262,-1225,481),(-1475,481,-1225,522),(-1597,262,-1545,412),(-1645,262,-1597,362),(-1695,262,-1645,312)],-20,70,34,9)}
BOXES=[b for v in BASES.values() for b in v[0]]
def without(zones):
    """the zones of people, with the bases cut out of them: only soldiers walk there. A zone is (name, low, high, ...)"""
    for x0,y0,x1,y1 in BOXES:
        o=[]
        for z in zones:
            (a,b,l),(c,d,h)=z[1],z[2]
            if x1<=a or x0>=c or y1<=b or y0>=d: o.append(z);continue
            for q in((a,b,x0,d),(x1,b,c,d),(max(a,x0),b,min(c,x1),y0),(max(a,x0),y1,min(c,x1),d)):
                if q[2]-q[0]>1 and q[3]-q[1]>1: o.append((z[0],[q[0],q[1],l],[q[2],q[3],h],*z[3:]))
        zones=o
    return zones
MOVE=law.MOVE
def areas(owner):
    """both bases as guarded ground: VI's rule for the grounds of a guarded place, its rows with soldiers for the guards"""
    t,E,z,_=next(p for p in pairs() if p[0]==(0x05F50ADB,));rows=[]
    for r in E:
        r=bytearray(r)
        if u(r,0x2c)==joaat('security_guard'): struct.pack_into('<I',r,0x2c,joaat('sa_army'))
        rows.append(bytes(r))
    A=[]
    for n,(B,low,high,_,_) in BASES.items():
        for i,b in enumerate(B): A.append(('base_%s_%d'%(n,i),[(b[0]+b[2])/2+MOVE[0],(b[1]+b[3])/2+MOVE[1],(low+high)/2],[(b[2]-b[0])/2,(b[3]-b[1])/2,(high-low)/2],z,rows,t))
    return build(owner,A)
def spots(B,n,floor,lanes,seed,gap,room=0):
    """n places on the open ground of a base, well apart; the outer ring first: that is where one keeps watch"""
    import random,math
    R=random.Random(seed);c=[]
    inside=lambda x,y: any(b[0]<=x<=b[2] and b[1]<=y<=b[3] for b in B)
    for x,y in sorted({(x,y) for b in B for x in range(int(b[0])//5*5,int(b[2]),5) for y in range(int(b[1])//5*5,int(b[3]),5)}):
        if all(inside(x+3*u,y+3*v) for u in(-1,1) for v in(-1,1)):
            x_,y_=x+R.uniform(-1,1)+MOVE[0],y+R.uniform(-1,1)+MOVE[1]
            for z0 in (17.5,13.,8.,3.,18.5,10.5,1.):
                g=floor(x_,y_,z0+MOVE[2],1.4)
                if g is not None: break
            if g is None or lanes(x_,y_,g): continue
            if room and any(floor(x_+room*math.cos(a),y_+room*math.sin(a),g,.7) is None for a in(0,1.57,3.14,4.71)): continue
            e=next((r for r in range(4,60,4) if not all(inside(x+r*math.cos(.785*k),y+r*math.sin(.785*k)) for k in range(8))),60);c.append((e+R.uniform(0,60),x_,y_,g))
    o=[]
    for _,x,y,g in sorted(c):
        if all(math.dist((x,y),q[:2])>gap for q in o): o.append((x,y,g))
        if len(o)==n: break
    return o
def aim(B,x,y):
    """the way a camera looks: to the middle of the yard it stands in, as in a circle of mathematics"""
    import math
    b=min((b for b in B),key=lambda b: max(b[0]+MOVE[0]-x,x-b[2]-MOVE[0],b[1]+MOVE[1]-y,y-b[3]-MOVE[1],0));return math.degrees(math.atan2((b[1]+b[3])/2+MOVE[1]-y,(b[0]+b[2])/2+MOVE[0]-x))
def guards(floor,lanes,head):
    import random,math
    R=random.Random(69);o=[];cam=[]
    for k,(n,(b,_,_,count,eyes)) in enumerate(BASES.items()):
        m=(b[0][0]+b[0][2])/2+MOVE[0],(b[0][1]+b[0][3])/2+MOVE[1]
        for x,y,g in spots(b,count,floor,lanes,k,17):
            d=(x-m[0],y-m[1]) if R.random()<.6 else (R.uniform(-1,1),R.uniform(-1,1));o.append((R.choice(('stand_wait','stand_armscrossed','stand_generic','stand_binoculars','stand_generic','stand_smoke')),'sa_army',x,y,g,head(*d)))
            if R.random()<.35 and (g2:=floor(x+1.3,y,g,.5)) is not None: o[-1]=o[-1][:5]+(head(1,0),);o.append(('stand_generic','sa_army',x+1.3,y,g2,head(-1,0)))
        for x,y,g in spots(b,eyes,floor,lanes,100+k,45 if k==0 else 30,1.2): cam.append((x,y,g,aim(b,x,y)))
    open('D:/VDLC/run/base_cameras.txt','w',newline='\n').write('\n'.join('%.2f %.2f %.2f %.0f'%c for c in cam)+'\n');print('soldiers',len(o),'cameras',len(cam));return o
POLE='prop_am_cctv_pole_03a'                                                                   # GTA VI's own camera on a pole
def camera_maps():
    """the poles stand in small maps of their own, one for each base: run/base_cameras.txt -> pop/new/cams.json"""
    import json,math,os,shutil
    from kit import Kit,W
    from v2vi import maps
    from v2vi.names import key64
    N='D:/SADLC/work/life/pop/new/';I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};os.makedirs(N+'cams',exist_ok=True);C=collections.defaultdict(list);out=[]
    for l in open('D:/VDLC/run/base_cameras.txt'):
        x,y,z,h=map(float,l.split());a=math.radians(h+90)/2                                   # the prop looks along -y; heading as in a circle of mathematics
        C[int(x>1200)].append(dict(archetype_word='0x%016X'%key64(POLE),archetype_name32='0x%08X'%joaat(POLE),position=[x,y,z],rotation=[0.,0.,-math.sin(a),math.cos(a)],scaleXY=1.,scaleZ=1.,lodDist=150.,lodLevel='ORPHANHD',flags=0,tintValue=0,
            archetype_lodDist=150.,bbMin=[-.833008,-.275391,-.063477],bbMax=[.833008,.279785,7.07129]))
    for k,e in C.items():
        n='sa_cams_%d'%k;j=Kit('m_'+n,I);base=dict(name=n,flags=0,contentFlags=maps.NEAR_MAP);inner,outer=maps._build(j,'alone',dict(base,entities=e));c=[(u+v)/2 for u,v in zip(*outer)];r=max(math.dist(x['position'][:2],c[:2]) for x in e)+180
        maps._build(j,'out',dict(base,entities=e,entitiesExtents=inner,streamingExtents=[[u-r for u in c],[u+r for u in c]]));f=N+'cams/%s.bin'%n;shutil.copyfile(j.folder+'/out/%s.stored.rsc'%n,f);shutil.rmtree(j.folder,ignore_errors=True);out.append((n,f))
    # a placed object finds its type only while a types file that declares it is loaded; VI declares its props anew in the file of every district, and so do we
    j=Kit('t_sa_props',I);v=dict(name=POLE,texture_dictionary='0x16CC3C2BBE3456C2',lodDist=150.,hdTextureDist=14.,flags=0x01D20000,specialAttribute=0,bbMin=[-.833008,-.275391,-.063477],bbMax=[.833008,.279785,7.07129],
        bsCentre=[0.,.002197,3.503907],bsRadius=3.673851,physicsDictionary='0x%08X'%joaat(POLE),assetType=1,fragment='0x%016X'%key64(POLE))                        # 1: a fragment, one that can break
    f=N+'cams/sa_props.bin';shutil.copyfile(maps._types(j,'sa_props.ityp',[v]),f);shutil.rmtree(j.folder,ignore_errors=True);out.append(('sa_props.ityp',f))
    json.dump(out,open(N+'cams.json','w'));print('cameras in',len(out),'maps',{k:len(v) for k,v in C.items()})
def trial(owner,count=26):
    P=pairs()[:count];A=[('trial_%d'%i,[1800+16.*i,5600+2502.,20.],[7.,20.,30.],z,E,t) for i,(t,E,z,n) in enumerate(P)]
    open('D:/VDLC/run/trial.txt','w').write('\n'.join('%s %g %g %s'%(a[0],a[1][0],a[1][1],','.join('%08X'%x for x in a[5])) for a in A));return build(owner,A)
if __name__=='__main__':
    b,o=trial('sa_americas');d=regions.parse(b);print(len(b),[('%08X'%k,len(x)) for k,x in d.blocks],len(o));print(open('D:/VDLC/run/trial.txt').read()[:400])
