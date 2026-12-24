"""find_text.py archive regex [start_MB end_MB]: every packed stream of a game archive whose text matches -> out/text/<archive>_<offset>.txt"""
import sys,os,re,mmap,zlib,struct
a,rx=sys.argv[1],re.compile(sys.argv[2].encode()); f=open(a,'rb'); m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ); s,e=(int(float(x)*1e6) for x in sys.argv[3:5]) if len(sys.argv)>4 else (0,len(m))
os.makedirs('D:/SANDY/out/text',exist_ok=True); n=0; p=s
for h in re.finditer(rb'\x78\xda',m[s:e]) if e-s<1.2e9 else ():
    o=s+h.start()
    if o%16: continue
    try: d=zlib.decompressobj(); t=d.decompress(m[o:o+4096],8192)
    except zlib.error: continue
    n+=1
    if t[:1] not in b'<\xef{#' and b'<' not in t[:64]: continue
    try: t=zlib.decompressobj().decompress(m[o:o+(8<<20)],16<<20)
    except zlib.error: continue
    if rx.search(t): q=f'D:/SANDY/out/text/{os.path.basename(a)}_{o:x}.txt'; open(q,'wb').write(t); print(q,len(t),t[:80])
print('streams',n)
