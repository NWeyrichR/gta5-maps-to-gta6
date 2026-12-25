"""chain_test.py: which stock chains take our writer as they are -> out/chains_ok.txt"""
import sys,struct
sys.path[:0]=['D:/GTAV/tools','D:/VC2VI/pylib','D:/VC2VI/tools']
from make_map import *; import make_map_veg as V
ok=[];bad={}; box=(-9e3,)*3+(9e3,)*3; E=[dict(name='x1',p=(0,0,0),lod=9.0)]
ref=None
for l in open('D:/GTAV/out/chains.txt'):
    w=l.split()
    if [w[2],w[6],w[10]]!=['1']*3: continue
    try:
        sig=[]
        for o in (w[1],w[5],w[9]):
            p=stock_page(int(o,16)); m=Meta(p); S=V.blocks(m); sig.append(tuple((b['hash'],b['size']) for b in m.blocks)); Meta(write_map(p,E,box,box))
            r=S[0xD3593FA6]; T=Meta(TT) if (TT:=globals().get('TP')) else None
        ok.append((l,sig)); 
        if w[0]=='5a2a4dbd728be8dc': ref=sig
    except Exception as x: bad[w[0]]=repr(x)[:80]
print('ok',len(ok),'bad',len(bad),list(bad.items())[:3]); import collections
print(ref); C=collections.Counter(str(s) for _,s in ok); print(len(C),[(n,k[:330]) for k,n in C.most_common(3)]); good=[l for l,s in ok if s==ref or [[h for h,_ in q] for q in s]==[[h for h,_ in q] for q in ref]]; print('same blocks as ours',len(good))
open('D:/GTAV/out/chains_ok.txt','w').writelines(sorted(good,key=lambda l:l[:16]!='5a2a4dbd728be8dc'))
