import struct,sys,glob,os
from collections import Counter
F=Counter();M=Counter()
for f in sys.argv[2:]:
    s=open(f,'rb').read(); Q=lambda o:struct.unpack_from('<Q',s,o)[0];P=lambda o:Q(o)&0xFFFFFFF;I=lambda o:struct.unpack_from('<I',s,o)[0]
    try:
        n=struct.unpack_from('<H',s,152)[0]
        for i in range(n):
            c=P(P(112)+8*i); fl=struct.unpack_from('<4I',s,P(136)+16*i); nv,nf=I(c+208),I(c+212); mats=[hex(Q(P(c+240)+8*k)) for k in range(min(s[c+288],4))] if Q(c+240)>>28==5 else []
            F[tuple(map(hex,fl))]+=1; M.update(mats)
            if sys.argv[1]=='v' and i==0:
                print(os.path.basename(f),'n',n,'root',s[:176].hex(' ',4)); print(' child',s[c:c+336].hex(' ',4)); print(' filter',[hex(x) for x in fl],'nv',nv,'nf',nf,'mats',mats)
                print(' matrix',struct.unpack_from('<16f',s,P(120)))
                p=P(c+136); print(' polys',s[p:p+64].hex(' ',2)); print(' matidx',s[P(c+280):P(c+280)+16].hex())
                t=P(c+304); print(' tree',s[t:t+112].hex(' ',4)); print(' nodes',s[P(t+80):P(t+80)+48].hex(' ',2))
    except Exception as e: print(f,'ERR',e)
if sys.argv[1]!='v':
    for k,v in F.most_common(14): print(v,k)
    print(M.most_common(20))
