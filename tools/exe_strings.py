"""exe_strings.py regex: strings of the game's file that match, with their rva"""
import re,struct,glob,sys,mmap
E=glob.glob('C:/Users/nic/Documents/GTAVI/game_scarlett_master*.exe')[0];f=open(E,'rb');b=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
pe=struct.unpack_from('<I',b,0x3c)[0];n=struct.unpack_from('<H',b,pe+6)[0];o=pe+24+struct.unpack_from('<H',b,pe+20)[0]
S=[struct.unpack_from('<IIII',b,o+40*i+8) for i in range(n)];R=re.compile(sys.argv[1].encode(),re.I);seen=set()
for m in re.finditer(rb'[ -~]{5,160}',b):
    t=m.group()
    if R.search(t) and t not in seen:
        seen.add(t);r=next((va+m.start()-raw for vs,va,rs,raw in S if raw<=m.start()<raw+rs),0);print(f'{r:x}',t.decode())
