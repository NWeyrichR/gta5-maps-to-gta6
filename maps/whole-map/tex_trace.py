"""tex_trace.py a b: follows every texture of tile (a, b): there or not, was its material ever registered (vc2vi_materials.log), is the material in the table now, and which wish its item has"""
import sys,re,collections,glob,os,struct;sys.path.insert(0,'D:/GTAV/tools');import tex_slots as s,tex_by_file as t,tex_mats as m,tex_items as I
a,b=map(int,sys.argv[1:3]);n,u,T=m.table();M=collections.defaultdict(set)
for l in open('C:/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_materials.log'):
    k,_,x=l.partition(' in ');[M[int(y,16)].add(int(k,16)) for y in x.partition('textures ')[2].split()]
W=collections.defaultdict(list)
for r,v in I.I.items():
    for x in v[3]: W[x].append((v[1][13]>>1&7,v[1][13]>>4&7))
for f in sorted(glob.glob(f'D:/GTAV/stream/vc2vi_ss/vc2vi_s?_{a}_m{-b}.zdr')+glob.glob(f'D:/GTAV/stream/vc2vi_ss/vc2vi_s?_{a}_m{-b}_*.zdr')):
    C=collections.Counter()
    for x in t.keys(f)[0]:
        there=x in t.K and s.S[t.K[x]][4]>0;reg=M.get(x,())
        C[('there' if there else 'missing','registered' if reg else 'never registered','in table' if any(k in T for k in reg) else 'not in table','wish %d'%max(w[0] for w in W[x]) if x in W else 'no item')]+=1
    print(os.path.basename(f)[:-4]);[print('   ',v,', '.join(k)) for k,v in C.most_common()]
