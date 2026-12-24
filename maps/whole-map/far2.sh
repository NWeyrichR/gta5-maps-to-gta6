#!/bin/bash
# far2.sh: far models as one mesh each, then the far versions
cd /d/GTAV; for k in lod slod; do bash tools/export_part.sh beach all $k; [ -s extract/beach_$k/mesh.txt ] || { echo "EMPTY MESH $k"; exit 1; }; done
mkdir -p out/far/zdr out/far/logs; nice -n 10 python tools/make_far.py beach || exit 1; [ -s out/far/list.txt ] || { echo EMPTY LIST; exit 1; }; wc -l < out/far/list.txt
JOBS=6 bash tools/build_far.sh; python tools/check_end.py out/far/zdr | cut -c1-200; echo "far check ${PIPESTATUS[0]}"; echo FAR ALL DONE $(date +%T)
