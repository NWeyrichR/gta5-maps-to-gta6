#!/bin/bash
# whole_area.sh <area> <parts>: a new area next to the finished ones, from the export to the map files (area_lists.py was run). Game closed. Every step stops the chain when it fails; run again, it goes on with what is missing.
cd /d/GTAV || exit 1; A=$1; N=$2; stop() { echo "STOPPED: $*"; exit 1; }; say() { echo "== $* $(date +%T)"; }
say export; bash tools/export_area.sh $A $N; for i in $(seq 0 $((N-1))); do tail -n 1 extract/$A$i.log | grep -q "^entities" || stop export $A$i; done; for k in lod slod; do [ -s extract/${A}_$k/mesh.txt ] || stop far export $k; done
grep -qw $A out/areas.txt || echo "$(cat out/areas.txt) $A" > out/areas.txt; bash tools/city_parts.sh || stop links
cat $(for a in $(cat out/areas.txt); do ls extract/lists/$a[0-9].txt; done) | tr -d '\r' | sort -u > extract/props/maps.txt
say textures; grep -q "POOL DONE" out/tex_$A.log 2>/dev/null || bash tools/add_textures.sh $A 2>&1 | tee out/tex_$A.log; grep -q "POOL DONE" out/tex_$A.log || stop textures
say data; grep -q "DATA DONE" out/data_$A.log 2>/dev/null || { cp out/tex_$A.log out/tex.log; bash tools/area_data.sh 2>&1 | tee out/data_$A.log; }; grep -q "DATA DONE" out/data_$A.log && ! grep -qE "exit [1-9]" out/data_$A.log || stop data
say tiles; ls extract/$A[0-9]/tiles | grep txt | sed 's/.txt//;s/_/ /' | sort -u > out/redo.txt; [ -s out/redo.txt ] || stop no tiles; [ -e out/ny/tiles_core_before_$A.txt ] || cp out/ny/tiles_core.txt out/ny/tiles_core_before_$A.txt
cat out/redo.txt out/ny/tiles_core_before_$A.txt | tr -d '\r' | sort -u | sort -n > out/ny/tiles_core.txt; echo "tiles to build $(wc -l < out/redo.txt), in all $(wc -l < out/ny/tiles_core.txt)"
cmp -s out/redo.txt out/redo/list.txt || { [ -e out/redo ] && mv out/redo out/old_redo_dir_$(date +%s); mkdir -p out/redo; cp out/redo.txt out/redo/list.txt; }   # stopped half way: finished tiles (out/redo/done) are kept
(AREA=city JOBS=${JOBS:-4} bash tools/remaster.sh out/redo.txt out/redo; python tools/check_end.py out/redo/tiles out/redo/detail | tail -4 | cut -c1-200; echo "check ${PIPESTATUS[0]}") 2>&1 | tee out/build_area.log
grep -q "^check 0" out/build_area.log && ! grep -q FAIL out/build_area.log || stop tiles
say finish; bash tools/finish_area.sh
