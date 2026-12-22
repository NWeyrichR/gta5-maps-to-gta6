#!/bin/bash
# install.sh: copy everything that is built (tiles, far scenery, archetypes, pause map, scripts, map plugin) into the VODKA folder; game closed
cd /d/VC2VI; V="/c/Users/nic/Desktop/vodka v0.4.13"; S="$V/mods/stream/vc2vi"
[ "$(pwsh -NoProfile -File tools/game.ps1 state | grep -c 'not running')" = 1 ] || echo "note: the game seems to be open"
mkdir -p "$S" && cp -u out/ny/tiles/*.zdr out/far/zdr/*.zdr out/ny/vc2vi_ny_all.ztyp out/far/vc2vi_far_all.ztyp out/maptile/minimap_*.zdd "$S/" && { cp out/lights/*.zmap "$S/" 2>/dev/null || echo "note: no light maps"; } || exit 1
cp out/phase1/vc2vi_probe.luau out/phase1/vc2vi_npcs.luau out/phase1/vc2vi_places.luau "$V/scripts/" && cp out/maptile/vc2vi_map.txt "$V/plugins/" && cp out/phase1/vc2vi_labels.txt "$V/plugins/" && cp plugin/target/release/vc2vi_map.dll "$V/plugins/vc2vi_map.asi" || exit 1
echo "installed: $(ls "$S" | wc -l) files, $(du -sm "$S" | cut -f1) MB"
