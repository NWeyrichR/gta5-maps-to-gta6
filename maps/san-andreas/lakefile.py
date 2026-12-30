"""lakefile.py: the records behind the water's side table (one per lake or canal piece of the stock game), with the piece that uses each (reads the running game)"""
import struct,collections
from mem import M
m=M();t=m.q(m.g+0x92DB3B0);c=m.r(t+0x140,60*68*12);cells=[struct.unpack_from('<hh',c,12*i) for i in range(60*68)]
total=max(n+f for n,f in cells if n>0);P=m.r(m.q(t),0x2C*total);o=m.q(t+0xC158);h=m.r(o,0x20);s=struct.unpack('<%dh'%total,m.r(m.q(o+0x10),2*total))
rec=m.q(o);cap,n=struct.unpack_from('<II',h,8);print('records %x cap %d n %d'%(rec,cap,n));own=collections.defaultdict(list)
for i,x in enumerate(s):
    if x>=0: own[x].append(i)
print('records used',len(own),'pieces per record',collections.Counter(len(v) for v in own.values()).most_common(5))
piece=lambda i:(struct.unpack_from('<4h',P,0x2C*i),round(struct.unpack_from('<f',P,0x2C*i+0x18)[0],2),P[0x2C*i+0x1C],P[0x2C*i+0x20:0x2C*i+0x2C].hex(' '))
b=m.r(rec,0x200);print('raw records');[print('%03x'%k,b[k:k+16].hex(' ',4),' '.join('%.3g'%v for v in struct.unpack_from('<4f',b,k))) for k in range(0,0x140,16)]
print('flags +28..2b by has record');print(collections.Counter((s[i]>=0,P[0x2C*i+0x28:0x2C*i+0x2C].hex(' ')) for i in range(total)).most_common(12))
for k in (0,1,2,700,1426): print(k,[piece(i) for i in own[k][:2]])
