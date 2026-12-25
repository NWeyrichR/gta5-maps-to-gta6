#!/bin/bash
# remaster.sh <list of tiles "x y"> <out folder>: the tiles with HD textures from the pools and without what GTA VI's own pieces replace, in their two parts:
# <out>/tiles (PART=base) and <out>/detail (PART=detail). Both are needed: a tile built whole stands twice in the game, once more in the old detail file.
cd /d/GTAV || exit 1; export AREA=${AREA:-beach}; L=$1; O=$2; mkdir -p $O/tiles $O/detail $O/done
while read x y; do z=$(stat -c %s extract/${AREA}*/tiles/${x}_$y.txt 2>/dev/null | awk '{s+=$1}END{print s+0}'); echo "$z $x $y base ss tiles"; echo "$((z/2)) $x $y detail sd detail"; done < <(tr -d '\r' < $L) | sort -rn | cut -d' ' -f2- > $O/jobs.txt
export O; xargs -a $O/jobs.txt -P ${JOBS:-4} -L 1 sh -c 'n="vc2vi_$3_$0_m${1#-}"; [ -e "$O/done/$n" ] && exit 0; PROPS=1 ATLAS_AREA=40 PART=$2 nice -n 10 python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/all $0 $1 $O/$4/$n.zdr --zbase 101 --mesh "extract/${AREA}*/tiles/$0_$1.txt" > out/ny/logs/$n.txt 2>&1 || grep -q "empty tile" out/ny/logs/$n.txt || { echo "FAIL $n"; exit 0; }; touch "$O/done/$n"'
echo REMASTER DONE $(ls $O/tiles | wc -l) $(ls $O/detail | wc -l) $(date +%T)
