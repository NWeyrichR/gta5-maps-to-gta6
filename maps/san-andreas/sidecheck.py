"""sidecheck.py: how long the water's side table really is, against the number of water pieces (reads the running game)"""
import struct
from mem import M
m=M();t=m.q(m.g+0x92DB3B0)
c=m.r(t+0x140,60*68*12);cells=[struct.unpack_from('<hh',c,12*i) for i in range(60*68)]
total=max(n+f for n,f in cells if n>0);print('table %x total %d'%(t,total))
o=m.q(t+0xC158);print('side object %x'%o,m.r(o,0x60).hex(' ',8))
for k in range(0,0x40,8):
    a=m.q(t+0xC140+k);print('table+%x'%(0xC140+k),'%x'%a)
s=m.q(o+0x10);b=m.r(s,2*total+256);v=struct.unpack('<%dh'%(len(b)//2),b)
print('side at %x, block size guess'%s,'entries -1: %d of %d, highest %d'%(v[:total].count(-1),total,max(v[:total])))
bad=[i for i,x in enumerate(v[:total]) if x!=-1];print('last entries that are set',bad[-5:]);print('around the end',v[total-24:total+40])
