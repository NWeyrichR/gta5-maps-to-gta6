#!/bin/bash
# prep_all.sh: after a cwx export (extract/ny2/hd, lod, int): cut into tiles, interior state, far meshes, cut-out textures
cd /d/VC2VI; python -I tools/prep_interior.py
rm -rf extract/ny2/all extract/ny2/lodall extract/ny2/intall extract/ny2/far; mkdir -p extract/ny2/far/tex
python -I tools/ny_split.py extract/ny2/all extract/ny2/hd & python -I tools/ny_split.py extract/ny2/lodall extract/ny2/lod & python -I tools/ny_split.py extract/ny2/intall extract/ny2/intp & python -I tools/make_far.py & wait
python -I - <<'P'
import shutil
R='D:/VC2VI/extract/ny2/'; have={}
for k in ('lod','hd'):
    for l in open(R+k+'/tex/textures.txt'):
        n=l.split()[0]
        if n not in have: have[n]=l; shutil.copyfile(f'{R}{k}/tex/{n}.bin',f'{R}far/tex/{n}.bin')
open(R+'far/tex/textures.txt','w').writelines(have.values())
I={}; C=set()
for k in ('lod','hd'):
    I.update({l.split()[0]:l.split() for l in open(R+k+'/tex/textures.txt')})
    for l in open(R+k+'/mesh.txt'):
        if l[0]=='g':
            p=l.split()
            if p[4] in '23' or p[4]=='1' and p[2].endswith('_a'): C.add(p[2])
with open('D:/VC2VI/out/cut.txt','w') as f:
    for n in sorted(C,key=lambda n:-int(I[n][1])*int(I[n][2]) if n in I else 0):
        if n in I and I[n][4]=='77': f.write(','.join((n,*I[n][1:4]))+'\n')
P
tr -d '\r' < out/cut.txt | xargs -P 8 -n 2 python tools/fix_alpha.py > out/alpha.txt 2>&1; grep -c Error out/alpha.txt; wc -l < out/alpha.txt
echo PREP DONE
