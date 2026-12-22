#!/bin/bash
# build_all.sh [x_min x_max]: rebuild tiles (all, or one x range for a quick test), biggest first so no giant is left for last
cd /d/VC2VI; a=${1:-0}; b=${2:-999}
tr -d '\r' < out/ny/tiles_core.txt | while read x y; do [ $x -ge $a ] && [ $x -le $b ] && echo "$(stat -c %s extract/ny2/all/tiles/${x}_$y.txt) $x $y"; done | sort -rn | cut -d' ' -f2- |
 xargs -P ${JOBS:-8} -L 1 sh -c 'n="vc2vi_ny_$0_m${1#-}"; python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/ny2/all $0 $1 out/ny/tiles/$n.zdr --zbase 101 --mesh extract/ny2/all/tiles/$0_$1.txt > out/ny/logs/$n.txt 2>&1 || echo "FAIL $n"'
