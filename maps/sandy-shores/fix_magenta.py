"""fix_magenta.py: GTA V has a few placeholder textures in pure magenta, repainted by its shaders. Makes them duct tape grey, in place."""
import struct
seen=set()
for k in ('all','far'):
    for l in open(f'D:/SANDY/extract/{k}/tex/textures.txt'):
        q=l.split()
        if 'neon' in q[0].lower() or max(int(q[1]),int(q[2]))>32 or q[4] not in('71','77'): continue
        p=f'D:/SANDY/extract/{k}/tex/{q[0]}.bin'
        with open(p,'rb') as f: d=bytearray(f.read())
        b=8 if q[4]=='71' else 16;o=b-8;hit=0;n=len(d)//b
        for i in range(n):
            a,c=struct.unpack_from('<HH',d,i*b+o)
            m=lambda v:(v>>11)>=26 and (v&31)>=24 and ((v>>5)&63)<=14
            if m(a) and m(c): hit+=1;struct.pack_into('<HHI',d,i*b+o,0x8C51,0x8C51,0)
        if hit and hit*2>=n:
            with open(p,'r+b') as f: f.write(d)
            seen.add(q[0])
print(*sorted(seen))
