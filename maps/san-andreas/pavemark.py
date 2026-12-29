"""pavemark.py: marks pavements and crossings in our walkable ground, along San Andreas' footpaths (pavement.py first). GTA VI starts people who walk of their own accord only on ground with
the mark. Measured on 16 squares of Vice City against VI's own pavement links: polygon +0x18 bit 27 lies on 97 % of the pavement and on 0.0 % of the ground away from it,
+0x20 bit 28 on 99 % of the crossings and nowhere else, +0x18 bit 12 on 91 % of the pavement. Changes the files of walk.py in place; may be run again"""
import sys,os,re,struct,math,pickle,collections
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
import numpy as np
from walk import wk,OUT
PAVED,OPEN,CROSS=1<<27,1<<12,1<<28;REACH=2.3
def places(b,slot=0x98,size=44):
    """where the records of a list lie in the file, as walkable.File reads them"""
    u=lambda f,o: struct.unpack_from('<'+f,b,o);p=lambda o: u('Q',o)[0]&0xFFFFFFF;h=p(slot);t,n=p(h+0x10),u('Q',h+0x20)[0]
    return [p(t+16*i)+size*k for i in range(n) for k in range(u('Q',t+16*i+8)[0])]
def one(a):
    f,near=a;b=bytearray(open(OUT+f,'rb').read());q=wk.File(bytes(b));at=places(b);assert all(bytes(b[o:o+44])==bytes(r) for o,r in zip(at,q.records)) and len(at)==len(q.records)
    P,Q=(np.array([l[k] for l in near],float).reshape(-1,3) for k in(0,1));X=np.array([l[2] for l in near],bool);D=(Q-P)[:,:2];L=(D**2).sum(1)+1e-9;n=[0,0];old=bytes(b)
    for k in range(q.proper):
        o=at[k];w,v=struct.unpack_from('<I',b,o+0x18)[0]&~(PAVED|OPEN),struct.unpack_from('<I',b,o+0x20)[0]&~CROSS
        if len(P):
            c=np.mean(q.at(k),0);t=np.clip(((c[:2]-P[:,:2])*D).sum(1)/L,0,1);d=np.linalg.norm(P[:,:2]+D*t[:,None]-c[:2],axis=1)+(np.abs(P[:,2]+(Q-P)[:,2]*t-c[2])>2)*99;m=d.argmin()
            if d[m]<REACH:
                if X[m]: w|=PAVED|OPEN;v|=CROSS;n[1]+=1
                elif not w&wk.ROAD: w|=PAVED|OPEN;n[0]+=1
        struct.pack_into('<I',b,o+0x18,w);struct.pack_into('<I',b,o+0x20,v)
    if bytes(b)!=old:
        bad=wk.problems(wk.File(bytes(b)));assert not bad,(f,bad[:2]);open(OUT+f,'wb').write(b)
    return n
if __name__=='__main__':
    from multiprocessing import Pool
    C=collections.defaultdict(list)
    for l in pickle.load(open('D:/SADLC/work/life/pave/links.pickle','rb')):
        i=[sorted({int((l[e][k]+wk.FAR+s)//wk.SIDE) for e in(0,1) for s in(-6,6)}) for k in(0,1)]
        for x in i[0]:
            for y in i[1]: C['%d_%d'%(x,y)].append(l)
    F=[(f,C.get(f,[])) for f in sorted(os.listdir(OUT)) if re.fullmatch(r'\d+_\d+',f)];F=[a for a in F if a[1]] if 'all' not in sys.argv else F
    with Pool(6) as p: r=p.map(one,F,4)
    print(len(F),'squares;',sum(a for a,_ in r),'polygons of pavement,',sum(a for _,a in r),'of crossings')
