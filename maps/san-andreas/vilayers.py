"""vilayers.py: which of GTA VI's layers hold spawner areas, and how such a layer and its files are described (study only)"""
import glob,struct,collections,sys,re,os
sys.path[:0]=['D:/VC2VI/pylib','D:/VDLC/ext/v2vi','D:/SADLC/tools']
from v2vi import regions
from v2vi.names import key64,joaat
import viareas
R='D:/SADLC/work/life/shp/hash_'
own=set()
for l in re.split(r'[\r\n]+',open('D:/VDLC/mods/vdlc_level_asked.txt',encoding='latin1').read()):
    m=re.match(r'\w+:/(levels/americas/gameshapes/.*)/layermanifest',l)
    if m: own.add(m[1])
A,_,_=viareas.areas(glob.glob('D:/SADLC/work/life/shp/*'));has=collections.Counter(a['f'] for a in A);print(len(own),'owners;',len(has),'files with areas')
txt=lambda b: b.split(b'\0')[0].decode('latin1')
def get(p):
    f=R+'%016x'%key64(p)
    if not os.path.exists(f): return None
    return regions.parse(open(f,'rb').read())
found=0;tails=collections.Counter();other=collections.Counter();mans=collections.Counter();show=collections.defaultdict(list)
for o in ['americascommon']:
    d=get(o+'/layermanifest')
    if not d: continue
    rows=next(b for k,b in d.blocks if k==0xEC610DF1)
    for i in range(0,len(rows)-0x117,0x118):
        r=rows[i:i+0x118];n=txt(r[0x14:0x114]).replace('.pso.meta','');l=get(o+'/'+n)
        if not l: continue
        fr=next((b for k,b in l.blocks if k==0x78BA5FA7),b'');lb=next(b for k,b in l.blocks if k==0x5852702F)
        for j in range(0,len(fr),0x140):
            q=fr[j:j+0x140];p=o+'/'+txt(q[:0x100]).replace('.pso.meta','');k='%016x'%key64(p);t=(q[0x108:0x110].hex(),struct.unpack_from('<f',q,0x130)[0],q[0x134:].hex())
            if k in has: found+=1;tails[t]+=1;mans[r[:0x10].hex(' ',4),lb[:8].hex(),lb[12:].hex(),r[0x10:0x14]==struct.pack('<I',joaat(n))]+=1;show[n].append((o.split('/')[-1],p.split('/')[-1],has[k]))
            elif os.path.exists(R+k): other[t]+=1
print('matched',found);print('AREA files: +108, range, rest',tails.most_common(8));print('OTHER files',other.most_common(8));print('manifest rows of area layers');[print('  ',v,k) for k,v in mans.most_common(12)]
print('layers with areas',[(n,len(v),v[0]) for n,v in sorted(show.items(),key=lambda x:-len(x[1]))[:15]])
