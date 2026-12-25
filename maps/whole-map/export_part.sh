#!/bin/bash
# export_part.sh <area> <part> [hd|lod|slod]: one part of an area's models -> extract/<area><part>/tiles; far models of the whole area (part "all": every list) -> extract/<area>_<kind>. The area's lists: extract/lists/<area><part>.txt (area_lists.py), its tiles: extract/lists/<area>.box
# GTA V's own heights: no CWX_RAMP. Never deletes a folder.
set -u; cd /d/GTAV || exit 1; k=${3:-hd}; n="$1$2"; if [ $k != hd ]; then n="$1_$k"; cat $(for q in extract/lists/$1[0-9].txt; do [ -e "${q%.txt}.strip" ] || echo $q; done) | sort -u > "extract/lists/$n.txt"; fi; out="extract/$n"
export CWX_SHIFT=3200,-9200,28; [ $k = hd ] && export CWX_TILES=$(cat "extract/lists/$n.strip" 2>/dev/null || cat "extract/lists/$1.box")   # <part>.strip: a box of its own, for tiles an earlier area left out; its far models are there already
 #   # far models: one mesh.txt, as make_far.py reads it
 [ -e "$out" ] && mv "$out" "out/old_${n}_$(date +%s)"; mkdir -p "$out"
nice -n 10 tools/cwx/bin4/cwx.exe world2 "D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced" "@extract/lists/$n.txt" "$out" zzz $k > "extract/$n.log" 2>&1
echo "$n: $(tail -n 1 "extract/$n.log")"
