#!/bin/bash
# export.sh [hd|lod ...]: GTA V -> extract/hd0..3 and extract/lod0..3 (see export_part.sh; older results move to out/old_*)
cd /d/SANDY || exit 1; for k in ${*:-hd lod}; do for i in 0 1 2 3; do echo "$k $i"; done | xargs -P 4 -L 1 bash tools/export_part.sh; done; echo EXPORT DONE
