"""tex_wish.py a b [name part]: materials of tile (a, b) in the game's table: the number kept with each (float), its wish and its textures, smallest number first"""
import sys,re,struct,collections,glob;sys.path.insert(0,'D:/GTAV/tools');import tex_slots as s,tex_by_file as t,tex_mats as m
a,b=map(int,sys.argv[1:3]);part=sys.argv[3] if len(sys.argv)>3 else '';n,u,T=m.table();K=set();F={}
for f in glob.glob(f'D:/GTAV/stream/vc2vi_ss/vc2vi_s?_{a}_m{-b}*.zdr'):
    q=f.replace('\\','/').split('/')[-1][:-4]
    if q.split('_')[3]!=f'm{-b}': continue
    for x in t.keys(f)[0]: F.setdefault(x,set()).add(q[6:].replace(f'_{a}_m{-b}',''))
R={}
for l in open('C:/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_materials.log'):
    k,_,x=l.partition(' in ');v=[int(y,16) for y in x.partition('textures ')[2].split()]
    if v: R[int(k,16)]=v
O=[]
for k,v in T.items():
    x=R.get(k,[]);
    if x and all(y in F for y in x) and any(part in s.N.get(y,'') for y in x):
        h,f,frame,p,q=struct.unpack('<IfIHH',v);O.append((f,h>>29,frame,p,q,sorted(set.intersection(*[F[y] for y in x])),[s.N[y] for y in x if y in s.N]))
for o in sorted(O): print('%.3g'%o[0],'wish',o[1],hex(o[2]),*o[3:])
