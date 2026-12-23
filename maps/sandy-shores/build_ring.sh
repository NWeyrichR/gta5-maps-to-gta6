#!/bin/bash
# build_ring.sh: far scenery and its collision
cd /d/SANDY || exit 1; JOBS=6 bash tools/build_far.sh; date +%T; bash tools/build_far_bounds.sh; echo ALL DONE $(date +%T)
