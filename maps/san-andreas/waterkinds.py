"""waterkinds.py: what the pieces of the sea and of the stock game's own lakes have in their unknown bytes (reads the running game)"""
import struct,collections
from mem import M
m=M();t=m.q(m.g+0x92DB3B0);c=m.r(t+0x140,60*68*12);cells=[struct.unpack_from('<hh',c,12*i) for i in range(60*68)]
total=max(n+f for n,f in cells if n>0);P=m.r(m.q(t),0x2C*total);K=collections.defaultdict(collections.Counter)
for i in range(total):
    p=P[0x2C*i:0x2C*i+0x2C];z=struct.unpack_from('<f',p,0x18)[0];k='sea' if abs(z-.3)<.01 else 'low' if z<2 else 'lake'
    for name,a,b in(('op',8,12),('20',0x20,0x24),('24',0x24,0x28),('28',0x28,0x2A),('2a',0x2A,0x2C),('1d',0x1D,0x20)): K[k,name][p[a:b].hex(' ')]+=1
for k in sorted(K): print(k,sum(K[k].values()),K[k].most_common(7))
