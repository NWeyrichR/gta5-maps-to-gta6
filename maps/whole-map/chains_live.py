"""chains_live.py: which of our stock chains the running game knows (packages of Leonida that are left out take their maps along) -> out/chains_live.txt"""
import sys,struct
sys.path[:0]=['D:/GTAV/tools','D:/VC2VI/pylib','D:/VC2VI/tools']
from gmem import Game
g=Game();S=g.base+0xA024230;n=struct.unpack('<I',g.rd(S+0x9C,4))[0];R=g.rd(g.q(S+0x38),n*0x30);K={struct.unpack_from('<Q',R,i*0x30+0x18)[0]:i for i in range(n)}
L=[l for l in open('D:/GTAV/out/chains_ok.txt')];ok=[l for l in L if all(int(l.split()[i],16) in K for i in (0,4,8))];print('maps',n,'chains',len(L),'live',len(ok));print('first 25',''.join('x' if l in ok else '.' for l in L[:25]))
open('D:/GTAV/out/chains_live.txt','w').writelines(ok)
A=[l.split() for l in open('D:/GTAV/out/chains.txt')];q=[w for w in A if all(int(w[i],16) in K for i in (0,4,8))];print('of all chains live',len(q));import collections;print(collections.Counter((w[2],w[6],w[10]) for w in q).most_common(6));open('D:/GTAV/out/chains_live_all.txt','w').writelines(' '.join(w)+'\n' for w in q)
