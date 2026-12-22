#!/bin/bash
# embed_all.sh: after a rebuild of tiles or far scenery that changes only looks: puts the existing collision back in, checks it, writes the archetypes (about 1 min)
cd /d/VC2VI
for z in out/ny/bounds/*.zbn; do echo out/ny/tiles/$(basename $z .zbn).zdr; done | xargs -P 5 -n 4 python tools/embed_bounds.py > out/embed.txt 2>&1 &
ls out/far/zdr/*.zdr | BOUNDS=D:/VC2VI/out/far/bounds xargs -P 5 -n 12 python tools/embed_bounds.py > out/far/embed.txt 2>&1 &
wait; grep -iE "error" out/embed.txt out/far/embed.txt; wc -l out/embed.txt out/far/embed.txt
F=""; for f in out/ny/tiles/*.zdr; do F="$F $(basename $f .zdr):$f"; done; python -I tools/make_ny_ztyp.py extract/ztyp_known/001009ad5000.sys out/ny/vc2vi_ny_all.ztyp $F | tail -1 &
F=""; for f in out/far/zdr/*.zdr; do F="$F $(basename $f .zdr):$f"; done; ZLOD=12000 python -I tools/make_ny_ztyp.py extract/ztyp_known/001009ad5000.sys out/far/vc2vi_far_all.ztyp $F | tail -1 &
wait; echo EMBED DONE
