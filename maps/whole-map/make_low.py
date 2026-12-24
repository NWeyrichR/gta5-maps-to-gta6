"""make_low.py [folder of the pool]: the first level of every texture of ours in one small file per pool, <k>.low, which the plugin keeps in memory: "VCL1", u32 number, then per texture u64 place in k.bin, u32 place in the data, u32 bytes; then the data.
First level = the first piece the game reads: 4 KB, or 64 KB for textures with one byte or more per pixel."""
import sys,struct,os,mmap
D=sys.argv[1] if len(sys.argv)>1 else 'D:/GTAV/out/pool'
for k in range(4):
    b=open(f'{D}/{k}.idx','rb').read();n=struct.unpack_from('<I',b,4)[0];o=8+n;fs,vs,end,et=struct.unpack_from('<4Q',b,o);sc,cnt,nc,gap=struct.unpack_from('<4I',b,o+32);o+=64;L=[]
    for i in range(cnt):
        a,bb,c,d=struct.unpack_from('<4I',b,o+16*i);p=(c&0x1FFFFF)*4096-vs-gap
        if p>=0: L.append((p,((a&0x3fff)+1)*((a>>14&0x3fff)+1)))
    L.sort();size=os.path.getsize(f'{D}/{k}.bin');assert L and len({p for p,_ in L})==len(L) and L[-1][0]<size
    with open(f'{D}/{k}.bin','rb') as f, open(f'{D}/{k}.low.tmp','wb') as w:
        rows=b'';at=0;E=[]
        for i,(p,px) in enumerate(L):
            s=(L[i+1][0] if i+1<len(L) else size)-p;l=min(s,65536 if s>px else 4096);E.append((p,l));rows+=struct.pack('<QII',p,at,l);at+=l
        w.write(b'VCL1'+struct.pack('<I',len(E))+rows)
        for p,l in E: f.seek(p);q=f.read(l);assert len(q)==l;w.write(q)
    os.replace(f'{D}/{k}.low.tmp',f'{D}/{k}.low');print(k,len(E),'textures',at>>20,'MB',flush=True)
