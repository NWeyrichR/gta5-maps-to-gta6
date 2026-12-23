"""flag_places.py: where GTA V's cloth flags hang -> out/flags.txt: kind x y z(top of the pole side) heading(degrees, away from the pole) width height, in GTA VI coordinates.
The side on the pole is the straight one: many points on the same x, y."""
import glob,collections,math
OUT=[];seen=set()
for t in ('25_-28','25_-27','24_-29','16_-15','16_-14','16_-13','15_-14','14_-16','13_-17'):
    for f in glob.glob(f'D:/SANDY/extract/hd?/tiles/{t}.txt'):
        kind=None;V=[]
        def close():
            if not kind or not V: return
            C=collections.defaultdict(list)
            for x,y,z in V: C[round(x,1),round(y,1)].append(z)
            (hx,hy),Z=max(C.items(),key=lambda q:(max(q[1])-min(q[1]))); far=max(V,key=lambda p:math.dist(p[:2],(hx,hy)))
            k=(kind,round(hx),round(hy),round(max(Z)))
            if k in seen: return
            seen.add(k);OUT.append((kind,hx-800,hy+9350,max(p[2] for p in V)-28,math.degrees(math.atan2(far[1]-hy,far[0]-hx)),math.dist(far[:2],(hx,hy)),max(Z)-min(Z)))
        for l in open(f,buffering=1<<22):
            if l[0]=='e':
                close();n=l.split()[1].lower();V=[];kind=n[10:].split('_')[0] if n.startswith('prop_flag_') else None
            elif kind and l[0]=='v': q=l.split(None,4);V.append(tuple(map(float,q[1:4])))
        close()
open('D:/SANDY/out/flags.txt','w').write(''.join('%s %.2f %.2f %.2f %.0f %.2f %.2f\n'%o for o in OUT));print(open('D:/SANDY/out/flags.txt').read())
