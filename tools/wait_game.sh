#!/bin/bash
# wait_game.sh <max seconds> <regex in vise.log>: returns at once on match, on game exit, or on timeout
V="/c/Users/nic/Desktop/vodka v0.4.13"; end=$(( $(date +%s) + $1 )); seen=0
while [ $(date +%s) -lt $end ]; do
  if tasklist //FI "IMAGENAME eq vodka.exe" 2>/dev/null | grep -q vodka.exe; then seen=1; elif [ $seen = 1 ]; then echo GAME-EXITED; exit 2; fi
  [ $seen = 1 ] && grep -qE "$2" "$V/vise.log" && { echo MATCH; exit 0; }
  sleep 1
done; echo TIMEOUT; exit 1
