#!/bin/bash
# tour.sh [script]: runs photo_tour.luau (or another list of places) in the running game, one picture per place -> out/look/tour_<name>.jpg (png)
cd /d/SANDY; V="/c/Users/nic/Desktop/vodka v0.4.13"; L="$V/vise.log"; mkdir -p out/look
for k in $(seq 1 60); do grep -aq "vc2vi: on at" "$L" && break; sleep 4; done; sleep 15
n0=$(wc -l < "$L"); cp "${1:-tools/luau/tests/photo_tour.luau}" "$V/scripts/zz_tour.luau"; seen=""
for k in $(seq 1 400); do
  r=$(tail -n +$((n0+1)) "$L" | grep -a "tour: ready" | awk '{print $NF}' | tr -d '\r' | tail -1)
  if [ -n "$r" ] && [ "$r" != "$seen" ]; then seen=$r; for q in 1 2 3 4 5 6; do pwsh -NoProfile -File tools/game.ps1 shot "D:/SANDY/out/look/burst_${r}_$q.png" >/dev/null; done; fi
  tail -n +$((n0+1)) "$L" | grep -aq "tour: end" && break; tasklist | grep -qi "^vodka.exe" || { echo "game closed"; break; }; sleep 1
done
rm -f "$V/scripts/zz_tour.luau"; tail -n +$((n0+1)) "$L" | grep -a "tour:" | cut -c1-160; ls -t out/look/tour_* | head -9
