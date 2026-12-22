#!/bin/bash
# build_far_part.sh: only the far pieces named in out/far/changed.txt (after make_far.py), then the hills and the far map
cd /d/VC2VI; grep -F -w -f out/far/changed.txt out/far/list.txt | tr -d '\r' | sort -k5 -n -r > out/far/part.txt
( export MAX_EDGE=1e9 MAX_HALF=1e9 RAD_ADD=9000 MAX_TEX=256
xargs -a out/far/part.txt -P 8 -L 1 sh -c 'rm -f out/far/zdr/$0.zdr out/far/zdr/$0_[b-z].zdr; python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/ny2/far $1 $2 out/far/zdr/$0.zdr --zbase 101 --size $3 --mesh out/far/$0.txt > out/far/logs/$0.txt 2>&1 || echo "FAIL $0"' )
export BOUNDS=D:/VC2VI/out/far/bounds
xargs -a out/far/part.txt -P 8 -L 1 sh -c 'case $0 in *farl*) MIN_AREA=0.25 python tools/ny_bound.py $1 $2 out/far/bounds/$0.zbn;; *) SIZE=$3 MESH=D:/VC2VI/out/far/$0.txt python tools/ny_bound.py $1 $2 out/far/bounds/$0.zbn;; esac || echo FAIL $0' > out/far/bounds_part.txt 2>&1; grep -E "FAIL|Error|no solid" out/far/bounds_part.txt
for n in $(cut -d' ' -f1 out/far/part.txt); do ls out/far/zdr/$n.zdr out/far/zdr/${n}_[b-z].zdr 2>/dev/null; done | xargs -P 6 -n 8 python tools/embed_bounds.py | grep -i error
bash tools/build_hills.sh; echo PART DONE
