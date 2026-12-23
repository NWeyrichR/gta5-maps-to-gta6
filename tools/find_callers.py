"""find_callers.py rva...: direct calls and jumps (e8/e9 rel32) to an address"""
import sys,struct,glob,array
E=glob.glob('C:/Users/nic/Documents/GTAVI/game_scarlett_master*.exe')[0];f=open(E,'rb');h=f.read(4096);pe=struct.unpack_from('<I',h,0x3c)[0];n=struct.unpack_from('<H',h,pe+6)[0];o=pe+24+struct.unpack_from('<H',h,pe+20)[0]
T={int(a,16) for a in sys.argv[1:]}
for i in range(n):
    s=struct.unpack_from('<8sIIIIIIHHI',h,o+40*i)
    if not s[9]&0x20000000: continue
    f.seek(s[4]); d=f.read(s[3])
    for sh in range(4):
        a=array.array('i'); a.frombytes(d[sh:sh+(len(d)-sh)//4*4]); b=s[2]+sh+4
        for k,v in enumerate(a):
            t=v+b+4*k
            if t in T and sh+4*k and d[sh+4*k-1] in (0xe8,0xe9): print(hex(t),'<-',hex(b+4*k-5),'call' if d[sh+4*k-1]==0xe8 else 'jmp')
