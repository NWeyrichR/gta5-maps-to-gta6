"""map_family.py k n: parent of every stock map (after map_scan.py): offset, own 64-bit name, parent's 64-bit name, flags, entities -> out/mapscan/fam<k>.txt.
Only the first 64 KB of each file are inflated: the root lies there in nearly all; the others are counted."""
import sys,struct,zlib
k,n=int(sys.argv[1]),int(sys.argv[2]); L=[l.split() for q in range(4) for l in open(f'D:/GTAV/out/mapscan/{q}.txt')]; L.sort(); L=L[len(L)*k//n:len(L)*(k+1)//n]; miss=0
with open('C:/Users/nic/Documents/GTAVI/levels.rpf','rb') as f,open(f'D:/GTAV/out/mapscan/fam{k}.txt','w') as o:
    for l in L:
        f.seek(int(l[0],16)+16); key=struct.pack('<Q',int(l[2],16)); s=zlib.decompressobj().decompress(f.read(65536),65536); p=s.find(key)
        while p>=0 and struct.unpack_from('<I',s,p-8)[0]!=int(l[1],16): p=s.find(key,p+1)
        if p<16 or p+0x20>len(s): miss+=1; continue
        o.write(f"{l[0]} {l[2]} {struct.unpack_from('<Q',s,p+0x18)[0]:016x} {l[4]} {l[6]}\n")
print('missed',miss)
