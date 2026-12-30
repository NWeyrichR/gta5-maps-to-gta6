"""whois.py: how a person looks in memory: the player's object, its first cells (reads the running game)"""
import struct
from mem import M
m=M();p=m.q(m.g+0xAB56E38);print('base %x player %x'%(m.g,p));b=m.r(p,0x100)
for k in range(0,0x100,16): print('%03x'%k,b[k:k+16].hex(' ',4))
v=m.q(p);print('table rva %x'%(v-m.g));l=m.q(p+0x20);print('line %x'%l,m.r(l,0x60).hex(' ',4))
