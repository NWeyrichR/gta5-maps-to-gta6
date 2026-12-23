"""make_scenarios.py: GTA V's scenario points (out/scn_v/*.ymt.xml, written by cwx scn) -> out/scenarios.txt
one line: GTA V type, x y z heading(degrees) in GTA VI coordinates, start hour, end hour, chance, model set, region file"""
import glob,re,math,sys,collections,xml.etree.ElementTree as ET
sys.path.insert(0,'D:/SANDY/tools');import area
CORE=area.tiles();out=[];C=collections.Counter()
for f in sorted(glob.glob('D:/SANDY/out/scn_v/*.xml')):
    try: root=ET.parse(f).getroot()
    except ET.ParseError: continue
    look=root.find('LookUps')
    if look is None: continue
    names=[(i.text or '').strip() for i in look.find('TypeNames')];sets=[(i.text or '').strip() for i in look.find('PedModelSetNames')]
    P=root.find('Points/MyPoints')
    for p in P if P is not None else []:
        g=lambda k,d=0:(lambda e:d if e is None else e.get('value',d))(p.find(k))
        o=p.find('vPositionAndDirection');x,y,z,w=(float(o.get(k)) for k in 'xyzw')
        q=area.place(x,y,z)
        if area.tile(q[0],q[1]) not in CORE: continue
        t=names[int(g('iType'))];ms=int(g('ModelSetId'));s=sets[ms] if 0<=ms<len(sets) else 'none'
        out.append(f"{t} {q[0]:.2f} {q[1]:.2f} {q[2]:.2f} {math.degrees(w)%360:.0f} {g('uTimeStartOverride')} {g('uTimeEndOverride')} {g('iProbability')} {s or 'none'} {f.replace(chr(92),'/').split('/')[-1].split('.')[0]}");C[t.lower()]+=1
open('D:/SANDY/out/scenarios.txt','w').write('\n'.join(sorted(set(out)))+'\n')
print(len(out));[print(n,t) for t,n in C.most_common()]
