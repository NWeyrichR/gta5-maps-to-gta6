#!/bin/bash
# export_part.sh <area> <part>: one part of an area's full models -> extract/<area><part>/tiles. The area's lists: extract/lists/<area><part>.txt (area_lists.py), its tiles: extract/lists/<area>.box
# GTA V's own heights: no CWX_RAMP. Never deletes a folder.
set -u; cd /d/GTAV || exit 1; n="$1$2"; out="extract/$n"
export CWX_SHIFT=3200,-9200,28 CWX_TILES=$(cat "extract/lists/$1.box"); [ -e "$out" ] && mv "$out" "out/old_${n}_$(date +%s)"; mkdir -p "$out"
nice -n 10 tools/cwx/bin3/cwx.exe world2 "D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced" "@extract/lists/$n.txt" "$out" zzz hd > "extract/$n.log" 2>&1
echo "$n: $(tail -n 1 "extract/$n.log")"
