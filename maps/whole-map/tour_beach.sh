#!/bin/bash
# tour_beach.sh <tour.luau>: photo tour that closes the "could not autosave" notice with Enter when the game stands still for 30 s
V="/c/Users/nic/Desktop/vodka v0.4.13"; L="$V/vise.log"; sleep ${WAIT:-45}
( for k in $(seq 1 90); do grep -aq "tour: ready" "$L" && break; sleep 3; done; for k in $(seq 1 60); do grep -aq "tour: end" "$L" && break; tasklist | grep -qi "^vodka.exe" || break; n=$(stat -c %Y "$L"); [ $(( $(date +%s) - n )) -gt 30 ] && { pwsh -NoProfile -File /d/SANDY/tools/game.ps1 key 13,28 | tail -1; echo "notice closed $(date +%T)"; sleep 12; }; sleep 4; done ) &
bash /d/SANDY/tools/tour.sh "$1" 2>&1; wait; grep -aE "water|road|border|only our" "$V/plugins/vc2vi_map.log" | cut -c1-160
