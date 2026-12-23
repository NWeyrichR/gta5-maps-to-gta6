#!/bin/bash
# run_layers.sh: builds what out/layers.txt lists (x y part kind folder)
cd /d/SANDY; export TEX; xargs -a out/layers.txt -P ${JOBS:-6} -L 1 sh -c 'n="vc2vi_$3_$0_m${1#-}"; PART=$2 python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" ${TEX:-extract/all} $0 $1 out/ny/$4/$n.zdr --zbase 101 --mesh "extract/hd?/tiles/$0_$1.txt" > out/ny/logs/$n.txt 2>&1 || { grep -q "empty tile" out/ny/logs/$n.txt || echo "FAIL $n"; }'
echo LAYERS DONE $(date +%T)
