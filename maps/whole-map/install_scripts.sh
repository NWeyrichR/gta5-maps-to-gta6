#!/bin/bash
# install_scripts.sh: scripts, lists and plugin tables of out/phase_beach -> the game's folder. Game closed
cd /d/GTAV; V="/c/Users/nic/Desktop/vodka v0.4.13"; P=out/phase_beach; tasklist | grep -qi "^vodka.exe" && { echo OPEN; exit 1; }
for f in $P/*.txt $P/*.bin; do cmp -s $f "$V/plugins/$(basename $f)" || { echo "plugin $(basename $f)"; cp $f "$V/plugins/"; }; done
rm -f "$V"/scripts/lib/vc2vi_roads_*.luau "$V"/scripts/lib/vc2vi_data_lamps_*.luau; cp $P/lib/*.luau "$V/scripts/lib/"; cp $P/vc2vi_beach.luau $P/vc2vi_npcs.luau "$V/scripts/"; ls "$V"/scripts/lib/vc2vi_* | wc -l
