#!/bin/bash
# build_all.sh [x_min x_max]: rebuild tiles (all, or one x range for a quick test), biggest first so no giant is left for last
cd /d/SANDY; a=${1:-0}; b=${2:-999}
while read x y; do [ $x -ge $a ] && [ $x -le $b ] && echo "$(stat -c %s extract/hd?/tiles/${x}_$y.txt 2>/dev/null | awk "{s+=\$1} END{print s+0}") $x $y"; done < ${TILES:-out/ny/tiles_core.txt} | sort -rn | awk '$1>0{print $2,$3}' |
 xargs -P ${JOBS:-8} -L 1 sh -c 'n="vc2vi_ss_$0_m${1#-}"; python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/all $0 $1 ${OUT:-out/ny/tiles}/$n.zdr --zbase 101 --mesh "extract/hd?/tiles/$0_$1.txt" > out/ny/logs/$n.txt 2>&1 || echo "FAIL $n"'
