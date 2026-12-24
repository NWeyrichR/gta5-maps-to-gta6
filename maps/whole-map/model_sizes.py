"""model_sizes.py plants rocks: extract/<kind>/mesh.txt + props.txt -> out/<kind>_v.txt: model, how many stand on the map, its box (own space)"""
import sys,re,collections;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
R='D:/GTAV/'
for k in sys.argv[1:]:
    n=collections.Counter(l.split(' ',1)[0] for l in open(f'{R}extract/{k}/props.txt'));d=open(f'{R}extract/{k}/mesh.txt','rb').read();B={}
    at=[m.start()+1 for m in re.finditer(rb'\ne ',d)];at=([0] if d[:2]==b'e ' else [])+at+[len(d)]
    for a,b in zip(at,at[1:]):
        m=d[a+2:a+90].split(None,1)[0].decode();v=np.array([l.split()[1:4] for l in d[a:b].split(b'\n') if l[:2]==b'v '],'f8')
        if len(v): B[m]=(*v.min(0),*v.max(0))
    with open(f'{R}out/{k}_v.txt','w',newline='\n') as o:
        for m,q in sorted(B.items(),key=lambda e:-n[e[0]]): o.write(f'{m} {n[m]} '+' '.join('%.2f'%x for x in q)+'\n')
    print(k,len(B),'of',len(n),'models; without a size',[m for m in n if m not in B][:20])
