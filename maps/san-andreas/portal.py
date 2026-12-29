"""portal.py : vdlc_portals.txt of the plugin (portal.rs): of each room its doorway, the hole in the house around it as measured, its box, and its models with the place of each mesh in the file"""
import sys;sys.argv=['x']
from leaks import *
from v2vi.names import key64
from v2vi import vi_body
def geometries(path):
    """places of the meshes in a model file: a record whose +8 is a vertex buffer (kind 9, 0x1601) and whose +0x40 leads to an index buffer (kind 8, 0x1380)"""
    h=vi_body.unstored(open(path,'rb').read())[0];o=[];used=lambda a: a==0x16F0 or not 0x16F0<a<0x1970;n=len(h);here=lambda q: (q&0xFFFFFFF) if q>>28==5 and (q&0xFFFFFFF)+0x50<=n else None
    for a in range(0,n-0x4F,8):
        vb=here(struct.unpack_from('<Q',h,a+8)[0])
        if vb is None or struct.unpack_from('<HHI',h,vb+0xC)!=(4,9,0x1601): continue
        vw=here(struct.unpack_from('<Q',h,a+0x40)[0])
        if vw is None: continue
        ib=here(struct.unpack_from('<Q',h,vw)[0])
        if ib is not None and struct.unpack_from('<HHI',h,ib+0xC)==(4,8,0x1380) and used(a): o.append(a)
    return o
def hole(n):
    q,S=street_of(n);return n,opening(S,q['half'],q['high'])
if __name__=='__main__':
    from multiprocessing import Pool
    t=time.time();DO=json.load(open(IN+'doors.json'));ML=pickle.load(open(IN+'models.pickle','rb'));PL=places();RN=sorted(I_)
    with Pool(7) as p: H=dict(p.imap_unordered(hole,range(len(DO))));fs=['sa_'+m for m in ML]
    have_=[f for f in fs if os.path.exists(IN+'out/%s.stored.rsc'%f)]
    with Pool(7) as p: GE=dict(zip(have_,p.map(geometries,[IN+'out/%s.stored.rsc'%f for f in have_])))
    L=['# made by portal.py: room: sill x y z, direction, hole x from, to, top, room lowest x y z, highest x y z; model: name, places of its meshes'];k=0
    for n,q in enumerate(DO):
        name,_,c=PL[n];assert name==q['room'];L.append('room '+' '.join('%.3f'%v for v in [*q['at'],q['deg'],*H[n],*q['lo'],*q['hi']]))
        for m in ML:
            if m.startswith('r%d_%d_'%(RN.index(name),c)) and GE.get('sa_'+m): L.append(('back' if m.endswith('_b') else 'model')+' %016x '%key64('sa_'+m)+' '.join('%x'%a for a in GE['sa_'+m]));k+=1
    open('D:/VDLC/mods/vdlc_portals.txt','w',newline='\n').write('\n'.join(L)+'\n')
    e=[f for f in have_ if not GE[f]];print(len(DO),'rooms',k,'models',sum(map(len,GE.values())),'meshes, without any:',e[:5],len(e),'%.0f s'%(time.time()-t))
    w=[(n,'%.1f..%.1f %.1f'%H[n]) for n in H if H[n][1]-H[n][0]>2.2 or H[n][2]>3.2];print('wide or high holes',len(w),sorted(w))
