#!/bin/bash
# finish_area.sh: after remaster.sh of the tiles in out/redo.txt (-> out/redo): collision, far versions, lamps, roads, people and the map files for all areas of out/areas.txt together. Game closed. Old files go to out/old_*.
set -o pipefail; cd /d/GTAV || exit 1; T=$(date +%s); AR=$(cat out/areas.txt); stop() { echo "STOPPED: $*"; exit 1; }
tasklist | grep -qi "^vodka.exe" && stop game is open; grep -q "^check 0" out/build_area.log || stop tiles not checked
if [ "${FROM:-}" != lamps ]; then   # FROM=lamps: collision and far versions are done
# collision
[ "${FROM:-}" = vb ] || PROPS=1 python tools/v_bound.py split 2>&1 | tail -2 | cut -c1-200
# FROM=vb: the split is done already (it takes the most memory of all steps)
ls out/vb/split | sed 's/.npy//' | PROPS=1 xargs -P ${JOBS:-4} -n 6 nice -n 10 python tools/v_bound.py build > out/vb.log 2>&1; n=$(grep -ciE 'error|traceback' out/vb.log); echo "COLLISION $(ls out/vb/zbn | wc -l) of $(ls out/vb/split | wc -l) errors $n $(date +%T)"; [ $n = 0 ] || stop collision
# far textures: names that were there stay as they are
cp extract/far/tex/textures.txt out/far_tex_before.txt; python - $AR <<'P' > out/cut_far.txt || stop far textures
import os,sys
A='D:/GTAV/extract/all/tex/';O='D:/GTAV/extract/far/tex/';old={l.split()[0] for l in open(O+'textures.txt')};have={}
for d in [A]+[f'D:/GTAV/extract/{a}_{k}/tex/' for a in sys.argv[1:] for k in('lod','slod')]:
    for l in open(d+'textures.txt'):
        q=l.split()
        if q[0] in have or not os.path.exists(d+q[0]+'.bin'): continue
        b=8 if q[4] in('71','80') else 16;z=os.path.getsize(d+q[0]+'.bin')
        while q[4] in('71','77','80','83') and int(q[1])>8 and 0<z<max(1,(int(q[1])+3)//4)*max(1,(int(q[2])+3)//4)*b: q[1]=str(int(q[1])//2);q[2]=str(int(q[2])//2)
        have[q[0]]=' '.join(q)+'\n'
        if not os.path.exists(O+q[0]+'.bin'): os.link(d+q[0]+'.bin',O+q[0]+'.bin')
        if d!=A and q[4]=='77' and q[0] not in old: print(','.join(q[:4]))
open(O+'textures.new','w').writelines(have.values());os.replace(O+'textures.new',O+'textures.txt');print(len(have),'far textures',file=sys.stderr)
P
echo "new far cut-outs $(wc -l < out/cut_far.txt)"; tr -d '\r' < out/cut_far.txt | xargs -r -P 4 -n 6 nice -n 10 python tools/fix_alpha.py > out/alpha_far.txt 2>&1; [ $(grep -c Error out/alpha_far.txt) = 0 ] || stop far cut-outs
# far versions
mkdir -p out/old_far_$T; mv out/far/* out/old_far_$T/; mkdir -p out/far/zdr out/far/logs
nice -n 10 python tools/make_far.py $AR || stop make_far; JOBS=${JOBS:-4} bash tools/build_far.sh | tee out/far_build.log; if grep -q FAIL out/far_build.log; then grep FAIL out/far_build.log | awk '{print $2}' > out/far_again.txt; echo "once more: $(wc -l < out/far_again.txt)"; ONLY=out/far_again.txt JOBS=1 bash tools/build_far.sh | tee out/far_build.log; fi; grep -q FAIL out/far_build.log && stop far models
python tools/check_end.py out/far/zdr > out/check_far.txt 2>&1 || stop far check
fi
# lamps, roads, people
for a in $AR; do cat extract/$a[0-9]/lights.txt; done | awk '!s[$0]++' > extract/city_lights.txt; LAMPS=D:/GTAV/extract/city_lights.txt python tools/make_lodlights.py 752494000 752498000 out/lights | tail -1 && python tools/lodlight_check.py > out/lamp_check.txt 2>&1; tail -1 out/lamp_check.txt | cut -c1-200; grep -q 'all checks passed' out/lamp_check.txt || stop lamps
python tools/make_roads.py > out/roads.log && head -2 out/roads.log && cp out/roads.bin out/phase_beach/vc2vi_roads.bin || stop roads; python tools/gen_npcs.py 2>&1 | tail -1
# the new tiles take their places
O=out/old_redo_$T; mkdir -p $O/tiles $O/detail
while read x y; do for d in "tiles ss" "detail sd"; do set -- $d; b=vc2vi_$2_${x}_m${y#-}; for f in out/ny/$1/$b.zdr out/ny/$1/${b}_*.zdr; do [ -e $f ] && mv $f $O/$1/; done; for f in out/redo/$1/$b.zdr out/redo/$1/${b}_*.zdr; do [ -e $f ] && mv $f out/ny/$1/; done; done; done < <(tr -d '\r' < out/redo.txt)
echo "tiles $(ls out/ny/tiles | wc -l) detail $(ls out/ny/detail | wc -l), put aside $(ls $O/tiles $O/detail | grep -c zdr), left $(ls out/redo/tiles out/redo/detail | grep -c zdr)"
python tools/model_sizes.py plants rocks || stop sizes; G="D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced"; nice -n 10 tools/cwx/bin5/cwx.exe ladders "$G" @D:/GTAV/extract/props/maps.txt D:/GTAV/out/ladders_v.txt 2>&1 | tail -1 || stop ladders
python tools/make_ladders.py 2>&1 | tail -2; bash out/beach_map.sh | grep -v "^wrote"; [ ${PIPESTATUS[0]} = 0 ] || stop map; echo AREA FINISHED $(date +%T)
