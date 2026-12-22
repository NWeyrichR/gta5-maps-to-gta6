#!/bin/bash
# build_bounds.sh: collision of every tile, biggest first, then into the tiles
cd /d/VC2VI; tr -d '\r' < out/ny/tiles_core.txt | while read x y; do n=vc2vi_ny_${x}_m${y#-}; [ -f out/ny/tiles/$n.zdr ] && echo "$(stat -c %s extract/ny2/all/tiles/${x}_$y.txt) $x $y $n"; done | sort -rn | cut -d' ' -f2- | xargs -P 8 -L 1 sh -c 'python tools/ny_bound.py $0 $1 out/ny/bounds/$2.zbn || echo FAIL $2' > out/bounds.txt 2>&1
grep -E "FAIL|Error" out/bounds.txt; wc -l < out/bounds.txt
for z in out/ny/bounds/*.zbn; do echo out/ny/tiles/$(basename $z .zbn).zdr; done | xargs -P 6 -n 4 python tools/embed_bounds.py > out/embed.txt 2>&1; grep -iE "error" out/embed.txt; wc -l < out/embed.txt
ls out/ny/bounds/*.zbn | xargs -P 8 -n 9 python tools/check_bounds.py | grep -v " 0 bad"; python -I tools/make_ny_ztyp.py extract/ztyp_known/001009ad5000.sys out/ny/vc2vi_ny_all.ztyp $(for f in out/ny/tiles/*.zdr; do echo -n "$(basename $f .zdr):$f "; done) | tail -1; echo BUILD DONE
