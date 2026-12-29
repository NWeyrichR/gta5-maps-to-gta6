"""viareas.py x y: GTA VI's own spawner areas round a place, beside one of ours, byte by byte (study only)"""
import glob,struct,collections,sys
sys.path[:0]=['D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
from v2vi import regions,spawner
def areas(files):
    out=[];parts=collections.Counter();kinds=collections.Counter()
    for f in files:
        b=open(f,'rb').read()
        if b[:4]!=b'PSIN': continue
        try: d=regions.parse(b)
        except Exception: continue
        root=d.blocks[d.root-1]
        if root[0]!=regions.SHAPES: continue
        _,k,ref=struct.unpack_from('<IIQ',root[1],0x10);nb=d.blocks[(ref&0xFFFFF)-1][1]
        for i in range(k):
            node=nb[(ref>>20)+i*0xE0:][:0xE0];name,id_,shape,_,np,where=struct.unpack_from('<IIQIIQ',node,0x10);sk,sb=d.blocks[(shape&0xFFFFF)-1];so=shape>>20
            for q in range(np):
                p=struct.unpack_from('<Q',d.blocks[(where&0xFFFFF)-1][1],(where>>20)+q*8)[0];pk,pb=d.blocks[(p&0xFFFFF)-1];parts['%08X'%pk]+=1
                if pk==spawner.AREA:
                    room,m,rows=struct.unpack_from('<IIQ',pb,(p>>20)+0x10);eb=d.blocks[(rows&0xFFFFF)-1][1] if m else b'';es=[eb[(rows>>20)+j*0x68:][:0x68] for j in range(m)];s=sb[so:so+0x60];kinds['%08X'%sk]+=1
                    out.append(dict(f=f[-16:],name=name,kind=sk,shape=s,node=node,area=pb[p>>20:][:0x28],e=es,at=struct.unpack_from('<3f',s,0x10) if len(s)>=0x1c else (9e9,9e9,0)))
    return out,parts,kinds
if __name__=='__main__':
    X,Y=map(float,sys.argv[1:3]);A,p,k=areas(glob.glob('D:/SADLC/work/life/shp/*'));print('parts',p.most_common(12));print(len(A),'areas, forms',k)
    print('kinds of entries',collections.Counter('%08X'%struct.unpack_from('<I',e,8)[0] for a in A for e in a['e']).most_common(10))
    B,_,_=areas(sorted(glob.glob('D:/SADLC/work/life/pop/new/reg/sa_americas_scenario_regions_sa_*')));print('ours',len(B))
    for a in sorted(A,key=lambda a: (a['at'][0]-X)**2+(a['at'][1]-Y)**2)[:4]+B[100:101]:
        print('\n',a['f'],'%08X %08X'%(a['name'],a['kind']),[round(v,1) for v in a['at']]);print(' node',a['node'].hex());print(' area',a['area'].hex());print(' form',a['shape'].hex())
        for e in a['e'][:4]: print('  e',e.hex())
