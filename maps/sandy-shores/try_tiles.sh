#!/bin/bash
# try_tiles.sh: tiles of out/decaltest/tiles get their collision and replace the ones in out/ny/tiles (old ones -> out/old_tiles), then types, map, install, start
cd /d/SANDY || exit 1
BOUNDS=D:/SANDY/out/ny/bounds python tools/embed_bounds.py out/decaltest/tiles/*.zdr
for f in out/decaltest/tiles/vc2vi_ss_*_m??.zdr; do n=$(basename $f .zdr); for o in out/ny/tiles/$n.zdr out/ny/tiles/${n}_?.zdr; do [ -e "$o" ] && { [ -e out/old_tiles/$(basename $o) ] && rm "$o" || mv "$o" out/old_tiles/; }; done; cp out/decaltest/tiles/$n*.zdr out/ny/tiles/; done
bash tools/make_types.sh out/ny/vc2vi_ss out/ny/tiles; python tools/gen_map.py | tail -2; bash tools/install.sh | tail -2; cp /d/VC2VI/plugin/vc2vi_map/target/release/vc2vi_map.dll "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_map.asi"; echo INSTALLED $(date +%T)
[ "$1" = start ] && bash tools/watch_start.sh
