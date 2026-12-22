#!/bin/bash
# build_far_bounds.sh: solid ground for the far scenery. farl_* (simple version of a tile): the big triangles of the FULL tile, so both
# versions have the same ground; faro_* (surroundings): what is seen. Then into the drawables and the far map.
cd /d/VC2VI; export BOUNDS=D:/VC2VI/out/far/bounds; rm -f out/far/bounds/*.zbn
tr -d '\r' < out/far/list.txt | sort -k5 -n -r | xargs -P 8 -L 1 sh -c 'case $0 in *farl*) MIN_AREA=0.25 python tools/ny_bound.py $1 $2 out/far/bounds/$0.zbn;; *) SIZE=$3 MESH=D:/VC2VI/out/far/$0.txt python tools/ny_bound.py $1 $2 out/far/bounds/$0.zbn;; esac || echo FAIL $0' > out/far/bounds.txt 2>&1
grep -E "FAIL|Error|no solid" out/far/bounds.txt | sort | uniq -c; echo bounds $(ls out/far/bounds | wc -l) $(du -sm out/far/bounds | cut -f1)MB
ls out/far/zdr/*.zdr | xargs -P 6 -n 12 python tools/embed_bounds.py > out/far/embed.txt 2>&1; grep -iE "error" out/far/embed.txt; wc -l < out/far/embed.txt
ls out/far/bounds/*.zbn | xargs -P 8 -n 12 python tools/check_bounds.py | grep -v " 0 bad"
F=""; for f in out/far/zdr/*.zdr; do F="$F $(basename $f .zdr):$f"; done; ZLOD=12000 python -I tools/make_ny_ztyp.py extract/ztyp_known/001009ad5000.sys out/far/vc2vi_far_all.ztyp $F | tail -1
echo FARBOUNDS DONE
