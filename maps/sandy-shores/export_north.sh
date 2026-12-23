#!/bin/bash
# export_north.sh: the north (hd5-8), then the far models of the whole map again (lod, slod)
cd /d/SANDY || exit 1; for i in 5 6 7 8; do echo hd $i; done | xargs -P 4 -L 1 bash tools/export_part.sh
for k in lod slod; do for i in 0 1 2 3; do echo $k $i; done; done | xargs -P 4 -L 1 bash tools/export_part.sh; echo EXPORT DONE $(date +%T)
