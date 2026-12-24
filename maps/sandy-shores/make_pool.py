"""make_pool.py [names.txt]: GTA V's textures in GTA VI's own texture pools, so that a tile only names them: each texture once in memory, its sharp mips loaded close by.
Largest copy of each: extract/hitex (GTA V's "+hi" dictionaries), else extract/all/tex. They go behind the end of the four pools data/ttdb/props/ttdb_props_k_3.ttpf (texture key & 3 = k).
-> out/pool/k.bin   the new data, read by the plugin (vc2vi_map) at offsets past the end of the stock file; no game file is changed
   out/pool/k.idx   'VCP1', u32 length of path, path, u64 file size, virtual size, new virtual size, etpf; u32 stock chunks, textures, new chunks, bytes of nothing before the new data; 16 B header; records 16 B; keys u64; first, second, middle, last stock chunk; new chunks u64
   out/pool/names.txt   texture, name in the pool, key, joaat, width, height, format
A new key has to sort behind the last stock key (its number is the place in the list), so a number is added to the name until its hash does."""
import sys,os,struct,re
sys.path[:0]=['D:/VC2VI/pylib','D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/ref/vise_src/VISE/scripts/stream-texture']
import numpy as np,ttpf
from concurrent.futures import ProcessPoolExecutor
G='C:/Users/nic/Documents/GTAVI/'; REL='data/ttdb/props/ttdb_props_%d_3.ttpf'; OUT='D:/SANDY/out/pool/'; U=np.uint64
SRC=('D:/SANDY/extract/hitex','D:/SANDY/extract/all/tex')
def joaat(s):
    h=0
    for c in s.encode(): h=(h+c)&0xFFFFFFFF; h=(h+(h<<10))&0xFFFFFFFF; h^=h>>6
    h=(h+(h<<3))&0xFFFFFFFF; h^=h>>11; return (h+(h<<15))&0xFFFFFFFF
def mm3(B):   # murmur3 x64 128, low half, of many texts of one length: B (n, len) bytes
    n,L=B.shape; P=np.zeros((n,(L+15)//16*16),'u1'); P[:,:L]=B; W=P.reshape(n,-1).view('<u8'); c1,c2=U(0x87C37B91114253D5),U(0x4CF5AD432745937F); h1=np.zeros(n,U); h2=np.zeros(n,U); rot=lambda x,r:(x<<U(r))|(x>>U(64-r))
    for i in range(L//16):
        h1=((rot(h1^(rot(W[:,2*i]*c1,31)*c2),27)+h2)*U(5)+U(0x52DCE729)); h2=((rot(h2^(rot(W[:,2*i+1]*c2,33)*c1),31)+h1)*U(5)+U(0x38495AB5))
    if L%16:
        i=L//16
        if L%16>8: h2=h2^(rot(W[:,2*i+1]*c2,33)*c1)
        h1=h1^(rot(W[:,2*i]*c1,31)*c2)
    h1=h1^U(L); h2=h2^U(L); h1=h1+h2; h2=h2+h1
    def f(k): k=(k^(k>>U(33)))*U(0xFF51AFD7ED558CCD); k=(k^(k>>U(33)))*U(0xC4CEB9FE1A85EC53); return k^(k>>U(33))
    return f(h1)+f(h2)
D6=np.array([list(b'%06d'%i) for i in range(1000000)],'u1')
def name_for(n,last):
    b=('vc2vi_'+n+'_').encode()
    for a in range(0,1000000,60000):
        d=D6[a:a+60000]; k=mm3(np.concatenate([np.tile(np.frombuffer(b,'u1'),(len(d),1)),d],1)); w=np.flatnonzero(k>last[(k&U(3)).astype(int)])
        if len(w): return (b+d[w[0]].tobytes()).decode(),int(k[w[0]])
    raise SystemExit('no name for '+n)
KIND={}
def kinds():
    """(bytes per block, width, height) -> how the game itself stores a texture of that size: (mode, near levels, levels, bits of word c above the place, word d).
    The last two follow from the size alone (one value for each of the 311 kinds in the four pools), so they are copied. A combination of our own (mode 0 for a
    512 x 512 BC1) loads too, but its far levels come out scrambled."""
    if not KIND:
        import collections; D=collections.defaultdict(collections.Counter)
        for k in range(4):
            for r in ttpf.read_pool_directory(G+REL%k)['records']:
                a,b,c,d=struct.unpack('<4I',r); m,near,f=b>>23,b&7,b>>3&255
                if 70<=f<=99 and m in(0,2,4,6): D[(8 if f in(70,71,72,79,80,81) else 16,(a&0x3FFF)+1,(a>>14&0x3FFF)+1)][(m,near,(a>>28)+near,c>>21,d)]+=1
        KIND.update({k:v.most_common(1)[0][0] for k,v in D.items()})
    return KIND
def tiled(levels,w,h,fmt):
    q=kinds().get((8 if fmt in(71,80) else 16,w,h))
    if not q or len(levels)<q[2]: q=(2,0,len(levels),0,0)   # no such size in the game, or too few levels: all of it at once
    m,near,n,c,d=q; levels=levels[:n]; L=ttpf.Layout(w,h,n,fmt,65536 if m==0 else 4096)
    out=np.zeros(L.size,'u1'); pat=(ttpf.PATTERNS_64K if m==0 else ttpf.PATTERNS_4K)[L.element.bit_length()-1]
    for l,data in zip(L.levels,levels):
        X,Y=np.arange(l.across),np.arange(l.down); xp=np.array([ttpf._part(pat,int(x)+l.tile_x,True) for x in X]); yp=np.array([ttpf._part(pat,int(y)+l.tile_y,False) for y in Y])
        at=(yp[:,None]|xp[None])+(0 if l.tail else l.offset+((Y//L.tile_down)[:,None]*(l.stored_across//L.tile_across)+(X//L.tile_across)[None])*L.tile)
        out[at[:,:,None]+np.arange(L.element)]=np.frombuffer(data,'u1').reshape(l.down,l.across,L.element)
    return out.tobytes(),ttpf.level_pieces(L),q
def one(a):
    n,path,w,h,lv,fmt=a; d=open(path,'rb').read(); e=8 if fmt in(71,80) else 16; L=[]; o=0
    for m in range(lv):
        s=max(1,((w>>m)+3)//4)*max(1,((h>>m)+3)//4)*e
        if o+s>len(d) or min(w>>m,h>>m)<4: break
        L.append(d[o:o+s]); o+=s
    if not L: return n,None
    try: return n,(w,h,fmt,*tiled(L,w,h,fmt))
    except ValueError as x: return n,str(x)
def main():
    os.makedirs(OUT,exist_ok=True); T={}
    for r in reversed(SRC):
        for l in open(r+'/textures.txt'):
            p=l.split()
            if len(p)<5 or int(p[4]) not in(71,77,80,83) or not os.path.exists(f'{r}/{p[0]}.bin') or p[0]=='vi_sand': continue
            T[p[0].lower()]=(p[0].lower(),f'{r}/{p[0]}.bin',*map(int,p[1:5]))
    if len(sys.argv)>1: w={x.lower() for x in open(sys.argv[1]).read().split()}; T={k:v for k,v in T.items() if k in w}
    pools=[ttpf.read_pool_directory(G+REL%k) for k in range(4)]; last=np.array([p['keys'][-1] for p in pools],U); print(len(T),'textures',flush=True)
    import collections; C=collections.Counter(); names={n:name_for(n,last) for n in sorted(T)}; print('named',flush=True)
    F=[open(OUT+f'{k}.tmp','wb') for k in range(4)]; S=[open(OUT+f'{k}.small','w+b') for k in range(4)]; I=[[] for _ in range(4)]; O=open(OUT+'names.tmp','w'); bad=[]
    with ProcessPoolExecutor(5) as ex:
        for n,q in ex.map(one,[T[n] for n in sorted(T)],chunksize=16):
            if not q or isinstance(q,str): bad.append((n,q)); continue
            w,h,fmt,data,pieces,(mode,near,lv,hc,hd)=q; nm,key=names[n]; k=key&3; at=S[k].tell(); S[k].write(data) if mode else None
            if not mode: at=F[k].tell(); F[k].write(data); assert len(data)%65536==0
            a=(w-1)|(h-1)<<14|(lv-near)<<28; b=near|fmt<<3|1<<21|mode<<23; I[k].append((key,at,not mode,(a,b,hc<<21,hd),pieces)); C[mode,near]+=1; O.write(f'{n} {nm} {key:016x} {joaat(nm):08x} {w} {h} {fmt}\n')
    O.close()
    for k,p in enumerate(pools):
        fs=os.path.getsize(G+REL%k); vs=p['virtual_size']; gap=-vs%65536; big=F[k].tell(); S[k].seek(0)
        while (q:=S[k].read(1<<24)): F[k].write(q)
        S[k].close(); os.remove(OUT+f'{k}.small'); F[k].close(); I[k]=[(key,gap+at+(0 if near else big),r,pc) for key,at,near,r,pc in I[k]]; assert fs%256==0; word=lambda v:(fs+v-vs)//256|(v//4096)<<30
        with open(G+REL%k,'rb') as h: h.seek(16); st=np.frombuffer(h.read(p['chunk_count']*8),'<u8'); h.seek(p['etpf']); head=bytearray(h.read(16))
        rec=b''.join(p['records']); keys=list(p['keys']); new=[int(x) for x in st[:-1]]+([word(vs)] if gap else [])
        for key,at,(a,b,c,e),pieces in sorted(I[k]):
            v=vs+at; rec+=struct.pack('<4I',a,b,c&~0x1FFFFF|v//4096,e); keys.append(key)
        for key,at,_,pieces in sorted(I[k],key=lambda x:x[1]):
            v=vs+at
            for s in pieces: new.append(word(v)); v+=s
        end=vs+gap+os.path.getsize(OUT+f'{k}.tmp'); assert end//4096<=0x1FFFFF and (fs+end-vs)//256<=0x3FFFFFF and keys==sorted(set(keys)); e=int(st[-1]); new.append(word(end)|e&~((1<<52)-1)|e&(15<<26))
        struct.pack_into('<II',head,8,len(keys),p['record_bytes']+256*len(I[k])); rel=(REL%k).replace('/','\\').encode(); n=p['chunk_count']
        open(OUT+f'{k}.idx.tmp','wb').write(b'VCP1'+struct.pack('<I',len(rel))+rel+struct.pack('<4Q4I',fs,vs,end,p['etpf'],n,len(keys),len(new),gap)+head+rec+np.array(keys,'<u8').tobytes()+st[[0,1,n//2,n-1]].tobytes()+np.array(new,'<u8').tobytes())
        print('pool',k,len(I[k]),'textures',round((end-vs)/1e6),'MB',flush=True)
    for k in range(4): os.replace(OUT+f'{k}.tmp',OUT+f'{k}.bin'); os.replace(OUT+f'{k}.idx.tmp',OUT+f'{k}.idx')
    os.replace(OUT+'names.tmp',OUT+'names.txt'); print('left out',len(bad),bad[:8],'(mode, near):',dict(C))
if __name__=='__main__': main()
