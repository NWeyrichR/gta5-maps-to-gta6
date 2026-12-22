#!/bin/bash
# build_interior.sh: bank interior (two halves: it crosses y -5200) as extra parts of the tiles 26_m26 and 26_m27, with its own collision
cd /d/VC2VI; mkdir -p out/int
for t in "26 -26" "26 -27"; do set -- $t; n=vc2vi_ny_$1_m${2#-}_int
 (DITHER=1 python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/ny2/intall $1 $2 out/ny/tiles/$n.zdr --zbase 101 --mesh extract/ny2/intall/tiles/$1_$2.txt
  MESH=D:/VC2VI/extract/ny2/intall/tiles/$1_$2.txt python tools/ny_bound.py $1 $2 out/ny/bounds/$n.zbn) & done; wait; echo INTERIOR DONE
