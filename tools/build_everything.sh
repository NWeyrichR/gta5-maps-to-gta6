#!/bin/bash
# build_everything.sh: far scenery, tiles, collision, maps, script (about 7 min; close the game first)
cd /d/VC2VI; bash tools/build_far.sh; rm -f out/ny/tiles/*.zdr out/ny/bounds/*.zbn; bash tools/build_all.sh; bash tools/build_interior.sh; bash tools/build_bounds.sh
bash tools/build_far_bounds.sh
bash tools/build_hills.sh
python tools/gen_script.py; echo EVERYTHING DONE
