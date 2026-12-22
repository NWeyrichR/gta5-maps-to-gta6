#!/bin/bash
# build_hills.sh: only the hill curtain (make_hills.py): drawables, collision, far map. After build_far.sh / build_far_bounds.sh.
cd /d/VC2VI; python tools/make_hills.py; grep farh out/far/list.txt | tr -d '\r' > out/far/hills.txt
export MAX_EDGE=1e9 MAX_HALF=1e9 RAD_ADD=9000 MAX_TEX=512
xargs -a out/far/hills.txt -P 6 -L 1 sh -c 'python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/ny2/far $1 $2 out/far/zdr/$0.zdr --zbase 101 --size $3 --mesh out/far/$0.txt > out/far/logs/$0.txt 2>&1 || echo "FAIL $0"'
export BOUNDS=D:/VC2VI/out/far/bounds
xargs -a out/far/hills.txt -P 6 -L 1 sh -c 'SIZE=$3 MESH=D:/VC2VI/out/far/$0.txt python tools/ny_bound.py $1 $2 out/far/bounds/$0.zbn || echo FAIL $0' > out/far/hill_bounds.txt 2>&1; grep -E "FAIL|Error|no solid" out/far/hill_bounds.txt
python tools/embed_bounds.py out/far/zdr/vc2vi_farh_*.zdr | tail -3; python tools/check_bounds.py out/far/bounds/vc2vi_farh_*.zbn | grep -v " 0 bad"
F=""; for f in out/far/zdr/*.zdr; do F="$F $(basename $f .zdr):$f"; done; ZLOD=12000 python -I tools/make_ny_ztyp.py extract/ztyp_known/001009ad5000.sys out/far/vc2vi_far_all.ztyp $F | tail -1
python tools/gen_script.py; echo HILLS DONE $(ls out/far/zdr/vc2vi_farh_* | wc -l)
