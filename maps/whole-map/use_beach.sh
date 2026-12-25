#!/bin/bash
# use_beach.sh on|off: the beach of Los Santos instead of the north, and back. Game closed. The north's plugin files and scripts wait in out/north_kept; its map files are not touched.
cd /d/GTAV || exit 1; V="/c/Users/nic/Desktop/vodka v0.4.13"; K=out/north_kept; P="$V/plugins"; S="$V/scripts"
tasklist | grep -qi "^vodka.exe" && { echo "close the game first"; exit 1; }
link() { pwsh -NoProfile -c "\$s='C:\Users\nic\Desktop\vodka v0.4.13\mods\stream'; \$i=Get-Item -LiteralPath \$s; if (\$i.LinkType -ne 'Junction') { throw 'not a junction' }; [IO.Directory]::Delete(\$s); New-Item -ItemType Junction -Path \$s -Target '$1' | Out-Null; (Get-Item -LiteralPath \$s).Target" || exit 1; }
PF="vc2vi_maps.txt vc2vi_areas.txt vc2vi_law.txt vc2vi_level.txt vc2vi_map.txt vc2vi_labels.txt vc2vi_pool.txt vc2vi_roads.bin vc2vi_static.txt vc2vi_waterquads.txt vc2vi_where.txt"
case $1 in
on) [ -e $K ] && { echo "the beach is on already"; exit 1; }
    for f in out/phase_beach/{vc2vi_beach.luau,vc2vi_static.txt,vc2vi_where.txt,vc2vi_pool.txt} stream/vc2vi_ss; do [ -e $f ] || { echo "missing $f"; exit 1; }; done
    mkdir -p $K/plugins $K/scripts/lib; for f in $PF; do [ -e "$P/$f" ] && mv "$P/$f" $K/plugins/; done
    mv "$S"/vc2vi_*.luau $K/scripts/; mv "$S"/lib/vc2vi_*.luau $K/scripts/lib/
    cp out/phase_beach/*.txt "$P/"; [ -e out/phase_beach/vc2vi_roads.bin ] && cp out/phase_beach/vc2vi_roads.bin "$P/"; cp out/phase_beach/*.luau "$S/"; cp out/phase_beach/lib/*.luau "$S/lib/"; link 'D:\GTAV\stream';;
off) [ -d $K/plugins ] || { echo "the north is on already"; exit 1; }
    for f in $PF; do rm -f "$P/$f"; done; for f in out/phase_beach/*.luau; do rm -f "$S/$(basename $f)"; done; for f in out/phase_beach/lib/*.luau; do rm -f "$S/lib/$(basename $f)"; done
    cp $K/plugins/* "$P/"; cp $K/scripts/*.luau "$S/"; cp $K/scripts/lib/*.luau "$S/lib/"; link 'D:\SANDY\stream'; mv $K out/north_kept_$(date +%s);;
*) echo "on or off"; exit 1;;
esac; echo "$1 done"
