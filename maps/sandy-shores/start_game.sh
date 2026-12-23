#!/bin/bash
# start_game.sh: starts the game with empty logs and presses enter until the world is in (about 3 minutes; call again with "wait" to go on waiting)
cd /d/SANDY; V="/c/Users/nic/Desktop/vodka v0.4.13"; T=$((SECONDS+100))
if [ "$1" != wait ]; then : > "$V/vise.log"; : > "$V/plugins/vc2vi_map.log"; : > "$V/plugins/vc2vi_faults.log"; pwsh -NoProfile -File tools/game.ps1 start; sleep 12; fi
while [ $SECONDS -lt $T ]; do
    grep -aq "vc2vi: ground" "$V/vise.log" && { echo "WORLD $(date +%T)"; break; }
    pwsh -NoProfile -File tools/game.ps1 state | grep -q "not running" && { echo "CLOSED $(date +%T)"; break; }
    pwsh -NoProfile -File tools/game.ps1 enter >/dev/null 2>&1; sleep 7
done
pwsh -NoProfile -File tools/game.ps1 state; grep -a "vc2vi:" "$V/vise.log" | tail -3; tail -2 "$V/plugins/vc2vi_faults.log" | cut -c1-900
