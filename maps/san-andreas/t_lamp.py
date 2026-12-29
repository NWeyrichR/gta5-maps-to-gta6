import sys,collections;sys.path[:0]=['D:/SADLC/tools'];from kit import *
from v2vi import metafile,lights
from v2vi.metafile import u
m=metafile.parse(vi_body.read(piece('types-am_beach.bin')))
for b in m.blocks:
    if b[0]==0x76B0C56C:
        for i in range(2): print(' '.join('%08x'%x for x in struct.unpack_from('<48I',b[1],192*i)))
c=m.class_of(0x76B0C56C);print('hours class',c.size,hex(c.check),[tuple(hex(x) for x in struct.unpack_from('<IIII',c.members,16*i)) for i in range(len(c.members)//16)])
c=m.class_of(0x82D6FC83);print('plain',c and [tuple(hex(x) for x in struct.unpack_from('<IIII',c.members,16*i)) for i in range(len(c.members)//16)])
for f in('types-am_streetlights','types-am_bollards'):
    m=metafile.parse(vi_body.read(piece(f+'.bin')));n=0;C=collections.Counter()
    for b in m.blocks:
        if b[0]!=lights.LIGHT: continue
        for i in range(len(b[1])//0x2A0):
            r=b[1][0x2A0*i:];g=lambda o,k='f': u(k,r,o)[0];n+=1
            row=(r[0x291],'int %.0f'%g(0x138),'fall %.1f exp %.1f'%(g(0x148),g(0x14C)),'fl %x t %x'%(g(0x140,'I'),g(0x144,'I')),'cor %.2f i %.2f z %.2f'%(g(0x168),g(0x174),g(0x178)),'cone %.0f %.0f'%(g(0x1B8),g(0x1BC)),'col',tuple(r[0x288:0x28B]),'flash',r[0x28B],'fade',tuple(r[0x28D:0x291]),'pos %.1f %.1f %.1f'%u('3f',r,0x120),'dir %.1f %.1f %.1f'%u('3f',r,0x1A0));C[row]+=1
    print(f,n);[print('  ',k,*r) for r,k in C.most_common(16)]
