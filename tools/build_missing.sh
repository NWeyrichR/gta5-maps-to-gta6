#!/bin/bash
# build_missing.sh: rebuild only the tiles listed in out/missing.txt ("x -y" per line), biggest first
cd /d/VC2VI; while read x y; do echo "$(stat -c %s extract/ny2/all/tiles/${x}_$y.txt) $x $y"; done < out/missing.txt | sort -rn | cut -d' ' -f2- |
 xargs -P ${JOBS:-8} -L 1 sh -c 'n="vc2vi_ny_$0_m${1#-}"; python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/ny2/all $0 $1 out/ny/tiles/$n.zdr --zbase 101 --mesh extract/ny2/all/tiles/$0_$1.txt > out/ny/logs/$n.txt 2>&1 || echo "FAIL $n"'
