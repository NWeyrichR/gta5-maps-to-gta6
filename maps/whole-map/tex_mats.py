"""tex_mats.py: the game's table of materials in use, by material key (image+0x7129080: u32 groups, u32 used, u64 place; a group is 0x190 bytes: 16 marks, 16 entries of 24 bytes: key u64, handle u32, float, u32, u16, u16)."""
import sys,struct,collections;sys.path.insert(0,'D:/GTAV/tools');import gmem
G=gmem.Game();B=G.base
def table():
    n,u,p=G.u('IIQ',B+0x7129080);raw=G.rd(p,0x190*n);T={}
    for g in range(n):
        for k in range(16):
            if raw[0x190*g+k]<0x80: o=0x190*g+0x10+24*k;T[struct.unpack_from('<Q',raw,o)[0]]=raw[o+8:o+24]
    return n,u,T
if __name__=='__main__':
    n,u,T=table();print('groups',n,'used',u,'read',len(T))
    for k,v in list(T.items())[:10]: print(hex(k),struct.unpack('<IfIHH',v))
    print('users',collections.Counter(struct.unpack('<IfIHH',v)[3] for v in T.values()).most_common(10));print('no item',sum(struct.unpack('<I',v[:4])[0]==0x80000000 for v in T.values()))
