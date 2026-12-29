import sys,struct,collections,re;sys.path[:0]=['D:/SADLC/tools'];sys.argv=['x']
from kit import *
from v2vi import regions
from v2vi.names import joaat
d=regions.parse(open(piece('vi-traffic.bin'),'rb').read())
print([('%08x'%k,len(x)) for k,x in d.blocks]);r=d.blocks[d.root-1][1];_,n,ref=struct.unpack_from('<IIQ',r,0x10);x=d.blocks[[k for k,_ in d.blocks].index(regions.NODE)][1]
t=open('D:/SADLC/work/life/common/hash_bbec4d5e76b342fa','rb').read().decode('utf8');NM={joaat(v)&0xffffffff:v for v in re.findall(r'<name>(\w+)<|Name>(\w+)<',t) for v in v if v}
def at(w,l): return d.blocks[(w&0xFFFFF)-1][1][w>>20:][:l]
for k in range(n):
    q=x[k*0xE0:][:0xE0];nm,=struct.unpack_from('<I',q,0x10);shape,=struct.unpack_from('<Q',q,0x18);kinds=struct.unpack_from('<I',q,0x24)[0];wh,=struct.unpack_from('<Q',q,0x28)
    f=struct.unpack('<8f',at(shape,0x30)[0x10:]) if shape else ();print(k,'%08x'%nm,'box',[round(v) for v in f],'kinds',kinds)
    for i in range(min(kinds,6)):
        w,=struct.unpack('<Q',at(wh,8*kinds)[8*i:8*i+8]);k_='%08x'%d.blocks[(w&0xFFFFF)-1][0];b=at(w,64);print('    ',k_,b.hex(),[NM[v] for v in struct.unpack('<16I',b.ljust(64,b'\0')) if v in NM])
