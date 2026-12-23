"""dis_strings.py rva before after: disassembly of the game's file with the strings and addresses it refers to"""
import re,struct,glob,sys,subprocess
E=glob.glob('C:/Users/nic/Documents/GTAVI/game_scarlett_master*.exe')[0];f=open(E,'rb');h=f.read(4096);pe=struct.unpack_from('<I',h,0x3c)[0];n=struct.unpack_from('<H',h,pe+6)[0];o=pe+24+struct.unpack_from('<H',h,pe+20)[0]
S=[struct.unpack_from('<IIII',h,o+40*i+8) for i in range(n)]
def rd(r):
    for vs,va,rs,raw in S:
        if va<=r<va+rs: f.seek(raw+r-va);return f.read(90)
L=[l for l in subprocess.run([sys.executable,'D:/SANDY/tools/sdis_rva.py',*sys.argv[1:4]],capture_output=True,text=True).stdout.splitlines() if 'int3' not in l]
for i,l in enumerate(L):
    t='';m=re.search(r'\[rip ([+-]) (0x[0-9a-f]+)\]',l);q=re.match(r'(?:>>|  ) ?([0-9a-f]+) ',L[i+1]) if i+1<len(L) else None
    if m and q:
        r=int(q[1],16)+int(m[1]+m[2],16);t=f'   ; {r:x}';b=rd(r)
        if b:
            s=b.split(b'\0')[0]
            if len(s)>2 and all(32<=c<127 for c in s): t+=' "'+s.decode()+'"'
    print(l+t)
