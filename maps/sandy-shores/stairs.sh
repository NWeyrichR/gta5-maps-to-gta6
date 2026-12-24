#!/bin/bash
# stairs.sh: runs stairs_test.luau in the running game while W is held -> out/look/stairs_0..3.png
cd /d/SANDY; V="/c/Users/nic/Desktop/vodka v0.4.13"; L="$V/vise.log"; n0=$(wc -l < "$L"); cp tools/luau/tests/stairs_test.luau "$V/scripts/zz_stairs.luau"
for k in $(seq 1 100); do tail -n +$((n0+1)) "$L" | grep -aq "stairs_test: ready" && break; sleep .2; done
pwsh -NoProfile -File tools/game.ps1 shot D:/SANDY/out/look/stairs_0.png >/dev/null
(pwsh -NoProfile -File tools/game.ps1 hold 87,17,6000 >/dev/null &); sleep 1.2; for q in 1 2 3; do pwsh -NoProfile -File tools/game.ps1 shot "D:/SANDY/out/look/stairs_$q.png" >/dev/null; done
for k in $(seq 1 60); do tail -n +$((n0+1)) "$L" | grep -aq "stairs_test: end" && break; sleep .3; done; rm -f "$V/scripts/zz_stairs.luau"; tail -n +$((n0+1)) "$L" | grep -a "stairs_test" | cut -c1-130
