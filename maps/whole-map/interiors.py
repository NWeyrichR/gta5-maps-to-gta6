"""interiors.py: where every interior stands: "interior <name> in <map> at X: Y: Z: X: Y: Z: W:" lines of the export logs (extract/<area><n>.log) -> out/interiors.txt "name x y z qx qy qz qw" (GTA V coordinates)
Its collision file is in the interior's own coordinates; v_bound.py puts it at each of these places."""
import glob,re,sys
N=r'([-\d.E]+)';S=set()
for f in sorted(glob.glob('D:/GTAV/extract/*[0-9].log')):
    for l in open(f,encoding='utf8',errors='ignore'):
        if l.startswith('interior '):
            m=re.match(rf'interior (\S+) in \S+ at X:{N} Y:{N} Z:{N} X:{N} Y:{N} Z:{N} W:{N}',l)
            if m: S.add((m[1].lower(),)+tuple(round(float(x),5) for x in m.groups()[1:]))
            else: print('not understood',l[:150])
open('D:/GTAV/out/interiors.txt','w',newline='\n').write(''.join(' '.join(map(str,s))+'\n' for s in sorted(S)));print(len(S),'interiors,',len({s[0] for s in S}),'kinds')
