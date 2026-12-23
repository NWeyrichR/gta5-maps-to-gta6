#!/bin/bash
# bench_wait.sh seconds: presses enter until the island script is ready, then waits for the end of the crossing; 0 = finished
cd /d/VC2VI; L="/c/Users/nic/Desktop/vodka v0.4.13/vise.log"; end=$((SECONDS+$1)); n=0
while [ $SECONDS -lt $end ]; do
  grep -q "bench drive end" "$L" && { echo FINISHED; exit 0; }
  if ! grep -q "vc2vi: probe ready" "$L" || ! grep -q "stream t300" "$L"; then n=$((n+1)); [ $((n%3)) = 0 ] && ! grep -q "probe ready" "$L" && pwsh -NoProfile -File tools/game.ps1 enter; fi
  sleep 3
done
echo "not yet: $(grep -c 'bench piece' "$L") pieces, $(grep -oE 'bench drive [a-z]+|stream t[0-9]+' "$L" | tail -1)"; exit 1
