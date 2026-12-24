"""tex_items.py file [file ...]: the texture manager's items (one per model in use) that hold textures of this .zdr: wish, level now, cap, priority, and how many of the file's textures each lists.
Items (image+0x98CC230, 16 bytes): u16 u8 u8 u16 users by wish, +6 +7 priority, +8 root node (18 bits) and number of textures, +0xC state, +0xD wish (bits 1-3) and level (4-6), +0xE cap (1-3).
Nodes (image+0x98CC2D8, 48 bytes, numbers from 1) form a tree: 4 texture keys (u64), +0x20 and +0x22 two branches (+0x24 bits 0-1 and 2-3 above them), +0x25 number of keys - 1, +0x26 their numbers in the list of tracked textures (u16)."""
import sys,struct,collections;sys.path.insert(0,'D:/GTAV/tools');import tex_slots as s,tex_by_file as t
G,B=s.G,s.B;n=G.u('I',B+0x98CC22C)[0];L=G.u(f'{n}Q',G.u('Q',B+0x98CC230)[0]);NB=G.u('Q',B+0x98CC2D8)[0];cap=G.u('I',G.u('Q',B+0x98CC210)[0]+0xC)[0]
raw=G.rd(NB,48*cap);I={}
for p in L:
    b=G.rd(p,16);w=struct.unpack_from('<I',b,8)[0];I[w&0x3FFFF]=[p,b,w>>18,[]]
def walk(r):
    out=[];todo=[r];seen=set()
    while todo:
        i=todo.pop()
        if not 0<i<=cap or i in seen: continue
        seen.add(i);o=48*(i-1);h=raw[o+0x24];c=raw[o+0x25]+1;a,b=struct.unpack_from('<HH',raw,o+0x20)
        out+=struct.unpack_from(f'<{min(c,4)}Q',raw,o);todo+=[a|(h&3)<<16,b|(h>>2&3)<<16]
    return out
for r in I: I[r][3]=walk(r)
def line(r):
    p,b,c,S=I[r];d,e=b[13],b[14];return 'item %x textures %3d (listed %3d) users %d/%d/%d/%d prio %3d %3d state %d wish %d level %d cap %d'%(p&0xffffff,c,len(S),*struct.unpack_from('<HBBH',b),b[6],b[7],b[12],d>>1&7,d>>4&7,e>>1&7)
if __name__=='__main__':
    for f in sys.argv[1:]:
        k,_=t.keys(f'D:/GTAV/stream/vc2vi_ss/{f}.zdr');S=k;best=sorted(((len(S&set(v[3])),r) for r,v in I.items()),reverse=True)[:3];print(f,len(k),'textures')
        for m,r in best: print('   %3d of them in'%m,line(r))
    C=collections.Counter((v[1][13]>>1&7,v[1][13]>>4&7) for v in I.values());print('all items (wish, level):',C.most_common(12),'sum of textures by level now',{l:sum(v[2] for v in I.values() if v[1][13]>>4&7==l) for l in range(5)})
