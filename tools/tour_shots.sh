#!/bin/bash
# tour_shots.sh <out dir> <first> <last> <max seconds>: one picture per tour point, stops early
V="/c/Users/nic/Desktop/vodka v0.4.13"; end=$(( $(date +%s) + $4 )); last=""
while [ $(date +%s) -lt $end ]; do
  t=$(sed -nE 's/.*vc2vi: tour ([0-9]+)\/.*/\1/p' "$V/vise.log" | tail -1)
  if [ -n "$t" ] && [ "$t" != "$last" ] && [ "$t" -ge $2 ] && [ "$t" -le $3 ]; then sleep 2; pwsh -NoProfile -File /d/VC2VI/tools/game.ps1 shot "$1/tour_$t.jpg"; last=$t; [ "$t" = "$3" ] && exit 0; fi
  tasklist //FI "IMAGENAME eq vodka.exe" | grep -q vodka.exe || { echo GAME-EXITED; exit 2; }
  sleep 0.5
done
