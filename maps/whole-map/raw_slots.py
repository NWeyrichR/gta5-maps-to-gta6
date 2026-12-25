"""raw_slots.py [seconds]: open-file table of the game's streamer for loose files (0x7BC7FC0 -> device: +0x18 number of slots, +0x20 slots of 0x18 bytes, first word -1 = free). Read only; prints the number in use and the highest seen"""
import sys,struct,time
sys.path.insert(0,'D:/VC2VI/tools');from gmem import Game
g=Game();rd=lambda a,n:g.rd(a,n)
o=0
while not o or rd(o,0x40) is None or struct.unpack('<I',rd(o+0x18,4))[0]<400:
    time.sleep(.05);o=struct.unpack('<Q',rd(g.base+0x7BC7FC0,8) or bytes(8))[0]
print('device %x'%o,rd(o,0x40).hex())
n,=struct.unpack('<I',rd(o+0x18,4));t,=struct.unpack('<Q',rd(o+0x20,8));top=0;end=time.time()+float(sys.argv[1] if len(sys.argv)>1 else 0)
while 1:
    n,=struct.unpack('<I',rd(o+0x18,4));t,=struct.unpack('<Q',rd(o+0x20,8));d=rd(t,n*24) or b'\xff'*24*n;u=sum(d[i*24:i*24+8]!=b'\xff'*8 for i in range(n))
    if u>top or time.time()>=end: top=max(top,u);print(time.strftime('%T'),'slots',n,'at %x'%t,'in use',u,'most',top,flush=True)
    if time.time()>=end: break
    time.sleep(.02)
vt=struct.unpack('<Q',rd(o,8))[0];print('methods',[hex(q-g.base) for q in struct.unpack('<40Q',rd(vt,320))])
