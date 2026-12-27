"""dff.py: RenderWare models (DFF), textures (TXD) and collision (COL) of San Andreas, as numpy arrays"""
import struct,numpy as np
def chunks(b,o,e):
    while o+12<=e:
        t,s,_=struct.unpack_from('<III',b,o);o+=12
        if o+s>e: s=e-o
        yield t,o,o+s;o+=s
def text(b,o,e): return b[o:e].split(b'\0')[0].decode('latin1').lower()
def material(b,o,e):
    r={'tex':None,'mask':None,'col':(255,)*4}
    for t,p,q in chunks(b,o,e):
        if t==1: r['col']=tuple(b[p+4:p+8])
        elif t==6:
            n=[text(b,x,y) for k,x,y in chunks(b,p,q) if k==2]
            r['tex']=n[0] if n else None;r['mask']=n[1] if len(n)>1 and n[1] else None
        elif t==3:
            for k,x,y in chunks(b,p,q):
                if k==0x253F2FC: r['env']=True
    return r
def geometry(b,o,e):
    g={'mats':[],'night':None,'fx':[]}
    for t,p,q in chunks(b,o,e):
        if t==1:
            f,nt,nv,nm=struct.unpack_from('<IIII',b,p);p+=16;ver=struct.unpack_from('<I',b,o+8)[0]
            native=f>>24&1;uv=(f>>16&0xFF) or (2 if f&0x80 else 1 if f&4 else 0)
            if ver<0x1003FFFF and ver>>16==0 : p+=12
            if native: raise ValueError('native geometry')
            g['col']=None
            if f&8: g['col']=np.frombuffer(b,np.uint8,nv*4,p).reshape(-1,4).copy();p+=nv*4
            g['uv']=[]
            for k in range(uv): g['uv'].append(np.frombuffer(b,np.float32,nv*2,p).reshape(-1,2).copy());p+=nv*8
            tr=np.frombuffer(b,np.uint16,nt*4,p).reshape(-1,4);p+=nt*8
            g['tri']=tr[:,[1,0,3]].astype(np.int32);g['tm']=tr[:,2].astype(np.int32)
            g['sphere']=struct.unpack_from('<4f',b,p);hv,hn=struct.unpack_from('<II',b,p+16);p+=24
            g['pos']=np.frombuffer(b,np.float32,nv*3,p).reshape(-1,3).copy() if hv else np.zeros((nv,3),np.float32);p+=nv*12 if hv else 0
            g['nrm']=np.frombuffer(b,np.float32,nv*3,p).reshape(-1,3).copy() if hn else None;g['flags']=f
        elif t==8: g['mats']=[material(b,x,y) for k,x,y in chunks(b,p,q) if k==7]
        elif t==3:
            for k,x,y in chunks(b,p,q):
                if k==0x253F2F9 and y-x>4 and struct.unpack_from('<I',b,x)[0]: g['night']=np.frombuffer(b,np.uint8,(y-x-4)//4*4,x+4).reshape(-1,4).copy()
                elif k==0x253F2F8: g['fx']=effects(b,x,y)
                elif k==0x50E:                                  # the split by material is the true one
                    _,n,_=struct.unpack_from('<III',b,x)
    return g
def effects(b,o,e):
    r=[];n,=struct.unpack_from('<I',b,o);o+=4
    for _ in range(n):
        if o+20>e: break
        x,y,z,t,s=struct.unpack_from('<3fII',b,o);o+=20
        if t==0 and s>=76:
            c=tuple(b[o:o+4]);far,rng,size,sh=struct.unpack_from('<4f',b,o+4);r.append(dict(p=(x,y,z),t=0,col=c,far=far,range=rng,size=size,show=b[o+20],flags=b[o+24],corona=text(b,o+25,o+49)))
        else: r.append(dict(p=(x,y,z),t=t))
        o+=s
    return r
def clump(b):
    """[(frame name, 4x4 matrix as rows right/up/at/pos of the whole chain, geometry)]"""
    out=[];top=[(t,p,q) for t,p,q in chunks(b,0,len(b)) if t==0x10]
    if not top: raise ValueError('no clump')
    F=[];N=[];G=[];A=[]
    for t,p,q in chunks(b,*top[0][1:]):
        if t==0xE:
            for k,x,y in chunks(b,p,q):
                if k==1:
                    n,=struct.unpack_from('<I',b,x)
                    for i in range(n):
                        v=struct.unpack_from('<12fiI',b,x+4+56*i);M=np.eye(4);M[:4,:3]=np.array(v[:12]).reshape(4,3)
                        F.append(M@F[v[12]] if v[12]>=0 else M)
                elif k==3:
                    nm=[text(b,u,w) for j,u,w in chunks(b,x,y) if j==0x253F2FE];N.append(nm[0] if nm else '')
        elif t==0x1A: G=[geometry(b,x,y) for k,x,y in chunks(b,p,q) if k==0xF]
        elif t==0x14: A+=[struct.unpack_from('<II',b,x) for k,x,y in chunks(b,p,q) if k==1]
    for f,g in A: out.append((N[f] if f<len(N) else '',F[f],G[g]))
    return out
def txd(b):
    """name -> (width, height, 'DXT1'|'DXT3'|'DXT5'|'RGBA', has alpha, [levels], mask name)"""
    out={}
    for t,p,q in chunks(b,0,len(b)):
        if t!=0x16: continue
        for k,x,y in chunks(b,p,q):
            if k!=0x15: continue
            for j,u,w in chunks(b,x,y):
                if j!=1: continue
                pl,fl=struct.unpack_from('<II',b,u);n=text(b,u+8,u+40);m=text(b,u+40,u+72)
                rf,d3,W,H,dep,lev,ty,cf=struct.unpack_from('<IIHHBBBB',b,u+72);o=u+88
                pal=None
                if rf&0x2000: pal=np.frombuffer(b,np.uint8,1024,o).reshape(-1,4);o+=1024
                elif rf&0x4000: pal=np.frombuffer(b,np.uint8,128 if dep==4 else 1024,o).reshape(-1,4);o+=len(pal)*4
                L=[];cc=struct.pack('<I',d3)
                fmt=cc.decode('latin1') if cc in(b'DXT1',b'DXT3',b'DXT5') else ('DXT1','DXT1','DXT3','DXT3','DXT5')[cf-1] if pl==8 and 1<=cf<=5 else 'RGBA'
                ww,hh=W,H
                for _ in range(lev):
                    s,=struct.unpack_from('<I',b,o);d=b[o+4:o+4+s];o+=4+s
                    if s==0: break
                    if fmt=='RGBA':
                        kind=rf>>8&15
                        if pal is not None: d=pal[np.frombuffer(d,np.uint8,ww*hh)].tobytes()
                        elif dep==32:
                            v=np.frombuffer(d,np.uint8,ww*hh*4).reshape(-1,4)[:,[2,1,0,3]].copy()
                            if kind==6: v[:,3]=255
                            d=v.tobytes()
                        elif dep==16:
                            v=np.frombuffer(d,np.uint16,ww*hh).astype(np.uint32)
                            if kind==3: c=[(v>>8&15)*17,(v>>4&15)*17,(v&15)*17,(v>>12)*17]
                            elif kind==2: c=[(v>>11)*255//31,(v>>5&63)*255//63,(v&31)*255//31,v*0+255]
                            else: c=[(v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31,(v>>15)*255 if kind==1 else v*0+255]
                            d=np.stack(c,1).astype(np.uint8).tobytes()
                        else: raise ValueError('pixels of %d bits, kind %d'%(dep,kind))
                    L.append(d);ww=max(1,ww//2);hh=max(1,hh//2)
                al=bool(cf&1) if pl==9 else bool(ty and rf>>8&15 in(1,3,5))
                out[n]=(W,H,fmt,al,L,m)
    return out
def cols(b):
    """[(model name, id, version, spheres [(center, radius, material)], boxes [(min, max, material)], vertices, faces, materials)]"""
    out=[];o=0
    while o+32<=len(b):
        cc=b[o:o+4];s,=struct.unpack_from('<I',b,o+4)
        if cc not in(b'COLL',b'COL2',b'COL3',b'COL4'): break
        n=text(b,o+8,o+30);i,=struct.unpack_from('<H',b,o+30);h=o+32
        if cc==b'COLL':
            p=h+40;S=[];B=[]
            c,=struct.unpack_from('<I',b,p);p+=4
            for k in range(c): r,x,y,z=struct.unpack_from('<4f',b,p);S.append(((x,y,z),r,b[p+16]));p+=20
            p+=4;c,=struct.unpack_from('<I',b,p);p+=4
            for k in range(c): v=struct.unpack_from('<6f',b,p);B.append((v[:3],v[3:],b[p+24]));p+=28
            c,=struct.unpack_from('<I',b,p);p+=4;V=np.frombuffer(b,np.float32,c*3,p).reshape(-1,3);p+=c*12
            c,=struct.unpack_from('<I',b,p);p+=4;f=np.frombuffer(b,np.uint8,c*16,p).reshape(-1,16);T=f[:,:12].copy().view(np.uint32).reshape(-1,3).astype(int);M=f[:,12]
        else:
            ns,nb,nf,nl,_,fl,os_,ob,ol,ov,of,op=struct.unpack_from('<HHHBBIIIIIII',b,h+40);a=o+4;S=[];B=[]
            for k in range(ns): x,y,z,r=struct.unpack_from('<4f',b,a+os_+20*k);S.append(((x,y,z),r,b[a+os_+20*k+16]))
            for k in range(nb): v=struct.unpack_from('<6f',b,a+ob+28*k);B.append((v[:3],v[3:],b[a+ob+28*k+24]))
            f=np.frombuffer(b,np.uint8,nf*8,a+of).reshape(-1,8);T=f[:,:6].copy().view(np.uint16).reshape(-1,3).astype(int);M=f[:,6]
            nv=int(T.max())+1 if nf else 0;V=np.frombuffer(b,np.int16,nv*3,a+ov).reshape(-1,3)/128.
        out.append((n,i,cc.decode(),S,B,np.asarray(V,float),T,M));o+=8+s
    return out
if __name__=='__main__':
    import sys,time,collections;sys.path.insert(0,'D:/SADLC/tools');from sa import *
    t=time.time();ide,ipl=lists();g=Img(G+'models/gta3.img');D,par=defs(ide);O=[p for p in places(ipl,g,D) if p[1]&0xFF==0 and p[4]<700]
    use=sorted({p[0] for p in O});bad=collections.Counter();tri=vt=0;V=collections.Counter();lights=0;miss=collections.Counter();TX={}
    for n in sorted({D[i][1] for i in use}|set(par.values())):
        if n+'.txd' in g.d:
            try: TX[n]=txd(g.get(n+'.txd'))
            except Exception as e: bad['txd '+str(e)]+=1
    tt=time.time()-t
    for i in use:
        m,x,*_=D[i]
        if m+'.dff' not in g.d: bad['no dff '+m]+=1;continue
        try: c=clump(g.get(m+'.dff'))
        except Exception as e: bad[f'{type(e).__name__} {str(e)[:50]}']+=1;continue
        for n,M,q in c:
            tri+=len(q['tri']);vt+=len(q['pos']);V['normals' if q['nrm'] is not None else 'no normals']+=1;V['night colours' if q['night'] is not None else 'day only']+=1;lights+=sum(e['t']==0 for e in q['fx'])
            if len(q['tri']) and (q['tri'].max()>=len(q['pos']) or q['tm'].max()>=len(q['mats'])): bad['index']+=1
            for a in q['mats']:
                k=a['tex']
                if not k: continue
                y=x
                while y and k not in TX.get(y,{}): y=par.get(y)
                if not y: miss[k]+=1
    f=collections.Counter(v[2] for d in TX.values() for v in d.values());px=sum(len(l) for d in TX.values() for v in d.values() for l in v[4])
    print('models',len(use),'triangles',tri,'vertices',vt,dict(V),'lights',lights,'bad',bad.most_common(12));print('textures',sum(map(len,TX.values())),dict(f),px>>20,'MB; not found',len(miss),miss.most_common(8))
    C={};[C.setdefault(c[0],c) for n in g.d if n.endswith('.col') for c in cols(g.get(n))]
    names={D[i][0] for i in use};print('collision',len(C),'for our models',len(names&set(C)),'faces',sum(len(C[n][6]) for n in names&set(C)),collections.Counter(c[2] for c in C.values()));print(round(tt,1),round(time.time()-t,1),'s')
