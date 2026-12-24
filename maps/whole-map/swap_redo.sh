#!/bin/bash
# swap_redo.sh <file with "check 0">: the rebuilt tiles take the place of the old ones (kept in out/old_redo_<time>), then the map files again and plugin + beach files into the game (closed)
cd /d/GTAV; for k in $(seq 1 200); do grep -q "^check" "$1" && break; sleep 3; done; grep -q "^check 0" "$1" || { echo NOT GOOD; exit 1; }
tasklist | grep -qi "^vodka.exe" && { echo game is running; exit 1; }
O=out/old_redo_$(date +%s); mkdir -p $O/tiles $O/detail
while read x y; do for d in "tiles ss" "detail sd"; do set -- $d; for f in out/ny/$1/vc2vi_$2_${x}_m${y#-}.zdr out/ny/$1/vc2vi_$2_${x}_m${y#-}_*.zdr; do [ -e $f ] && mv $f $O/$1/; done; for f in out/redo/$1/vc2vi_$2_${x}_m${y#-}.zdr out/redo/$1/vc2vi_$2_${x}_m${y#-}_*.zdr; do [ -e $f ] && mv $f out/ny/$1/; done; done; done < <(tr -d '\r' < out/redo.txt)
echo "old $(ls $O/tiles $O/detail | grep -c zdr) now $(ls out/ny/tiles | wc -l) $(ls out/ny/detail | wc -l), left in redo $(ls out/redo/tiles out/redo/detail | grep -c zdr)"
bash out/beach_map.sh | grep -vE "^wrote"; [ ${PIPESTATUS[0]} = 0 ] || exit 1
V="/c/Users/nic/Desktop/vodka v0.4.13"; cp out/phase_beach/*.txt out/phase_beach/*.bin "$V/plugins/"; cp out/phase_beach/*.luau "$V/scripts/"; cp --remove-destination /d/VC2VI/plugin/target/release/vc2vi_map.dll "$V/plugins/vc2vi_map.asi"; echo SWAPPED $(date +%T)
