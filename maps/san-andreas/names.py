"""names.py: San Andreas' own names of places, for the pause map and for the plate above the minimap. Reads data/info.zon and text/american.gxt.
Result D:/VDLC/mods/vdlc_names.txt: `label style x y z name` and `area x y z radius name`"""
import sys,struct,zlib,collections,math;sys.path[:0]=['D:/SADLC/tools']
import numpy as np
from sa import G
B='D:/SADLC/work/whole/'
def texts():
    b=open(G+'text/american.gxt','rb').read();T={}
    for i in range(struct.unpack_from('<I',b,8)[0]//12):
        name,at=struct.unpack_from('<8sI',b,12+12*i)
        if name.split(b'\0')[0]!=b'MAIN': continue
        k=struct.unpack_from('<I',b,at+4)[0];q=at+16+k
        for j in range(k//8): a,h=struct.unpack_from('<II',b,at+8+8*j);e=b.index(b'\0',q+a);T[h]=b[q+a:e].decode('cp1252')
    return T
def zones():
    T=texts();R=collections.defaultdict(list)
    for l in open(G+'data/info.zon',encoding='latin1'):
        z=[x.strip() for x in l.split(',')]
        if len(z)<10: continue
        n=T.get(zlib.crc32(z[9].upper().encode())^0xffffffff)
        if n: v=[float(x) for x in z[2:8]];R[n].append((v[0]+1800,v[1]+5600,v[2],v[3]+1800,v[4]+5600,v[5]))
    return R
def doors():
    import os
    for r,_,f in os.walk(G+'data/maps'):
        for n in f:
            if not n.lower().endswith('.ipl'): continue
            s=None
            for l in open(os.path.join(r,n),encoding='latin1'):
                l=l.strip()
                if l and l.isalpha() and l.islower(): s=l;continue
                if s=='enex':
                    p=[x.strip() for x in l.split(',')]
                    if float(p[2])<900: yield p[13].strip('"'),float(p[0])+1800,float(p[1])+5600,float(p[2])
WIDE={'Los Santos','San Fierro','Las Venturas'}
LAND={'Red County','Tierra Robada','Bone County','Whetstone','Flint County'}
TOWN={'Mount Chiliad','Fort Carson','Angel Pine','Palomino Creek','Blueberry','Montgomery','Dillimore','Bayside','El Quebrados','Las Barrancas','Las Payasadas','Easter Bay Airport','Los Santos International','Las Venturas Airport','Restricted Area','The Sherman Dam','Verdant Meadows','Back o Beyond','Hunter Quarry'}
SKIP=('Julius','Intersection','Harry Gold','Bay Tunnel','Bridge','Tunnel','Station','Garver','Mako')      # too fine for a name on the map; the plate has them
def main():
    R=zones();f=np.load(B+'mapsource.npz');c=f['tri'].mean(1);o=[]
    def high(x,y): d=(np.abs(c[:,0]-x)<60)&(np.abs(c[:,1]-y)<60);return float(np.percentile(c[d,2],80)) if d.any() else 0.
    for n,b in R.items():
        a=np.array([(q[3]-q[0])*(q[4]-q[1]) for q in b]);x=sum(a*[(q[0]+q[3])/2 for q in b])/a.sum();y=sum(a*[(q[1]+q[4])/2 for q in b])/a.sum()
        s='far' if n in WIDE|LAND else 'town' if n in TOWN else None if any(w in n for w in SKIP) else 'area' if a.sum()>9e4 else 'spot'
        if s: o.append('label %s %.0f %.0f %.0f %s'%(s,x,y,max(high(x,y),0)+30,n))
        for q in b:                                     # a long box becomes several balls
            w,h=q[3]-q[0],q[4]-q[1];m=max(min(w,h),max(w,h)/4);i,j=max(1,round(w/m)),max(1,round(h/m))
            for u in range(i):
                for v in range(j): o.append('area %.0f %.0f 20 %.0f %s'%(q[0]+(u+.5)*w/i,q[1]+(v+.5)*h/j,math.hypot(w/i,h/j)*.46,n))
    # icons: the doors of San Andreas' shops (enex), its hospitals and its stations. Sprites: docs/PAUSE-MAP.md
    SP=dict(AMMUN=('66DB6F9D','Ammu-Nation'),BARBER=('93B89D7C','Barber'),FDCHICK=('849B1D6F',"Cluckin' Bell"),FDBURG=('849B1D6F','Burger Shot'),FDPIZA=('849B1D6F','Well Stacked Pizza'),POLICE=('D244B25D','Police Station'),X7_11=('48B01986','24/7'),BAR1=('944EC65D','Bar'),BAR2=('944EC65D','Bar'),UFOBAR=('944EC65D',"Lil' Probe Inn"),CARLS=('9386A142','The Johnson House'))
    seen=[]
    for n,x,y,z in doors():
        for k,(h,w) in SP.items():
            if n.startswith(k) and not any(q[0]==w and math.hypot(q[1]-x,q[2]-y)<60 for q in seen): seen.append((w,x,y));o.append('icon %s %.0f %.0f %.0f %s'%(h,x,y,z,w))
    for x,y in((1180,-1324),(2032,-1414),(-2655,638),(1607,1817),(-2204,-2309),(-316,1049),(-1514,2523),(1241,330)): o.append('icon 46D5D7EC %d %d %.0f Hospital'%(x+1800,y+5600,max(high(x+1800,y+5600),0)+2))
    for n in('Unity Station','Market Station','Cranberry Station','Linden Station','Yellow Bell Station'):
        for q in R.get(n,[])[:1]: x,y=(q[0]+q[3])/2,(q[1]+q[4])/2;o.append('icon C55BD936 %.0f %.0f %.0f %s'%(x,y,max(high(x,y),0)+2,n))
    open('D:/VDLC/mods/vdlc_names.txt','w',encoding='utf-8',newline='\n').write('\n'.join(o)+'\n');print(collections.Counter(' '.join(l.split()[:2]) if l[0]!='a' else 'area' for l in o))
main()
