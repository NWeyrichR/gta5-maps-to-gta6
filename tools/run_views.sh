#!/bin/bash
# run_views.sh name "hours" "x y z heading pitch": starts the game, waits for the world, takes one picture for each hour (out/look/<name>_<hour>.jpg), closes it. One retry if the game closes while loading.
cd /d/SANDY; V="/c/Users/nic/Desktop/vodka v0.4.13"; name=$1; hours=$2; view=$3
for try in 1 2; do
    timeout 60 bash tools/start_game.sh >/dev/null 2>&1; T=$((SECONDS+200)); ok=
    while [ $SECONDS -lt $T ]; do
        grep -aq "vc2vi: ground" "$V/vise.log" && { ok=1; break; }
        pwsh -NoProfile -File tools/game.ps1 state | grep -q "not running" && { echo "$name closed while loading"; break; }
        pwsh -NoProfile -File tools/game.ps1 enter >/dev/null 2>&1; sleep 8
    done
    [ $ok ] && break
done
[ $ok ] || { echo "$name FAILED"; exit 1; }
for h in $hours; do rm -f out/look/rv?.jpg; timeout 45 bash tools/views.sh rv $h "$view" "$view" >/dev/null 2>&1; [ -f out/look/rv2.jpg ] && mv out/look/rv2.jpg out/look/${name}_$h.jpg || echo "$name $h no picture"; done
rm -f "$V/scripts/vc2vi_view.luau"; pwsh -NoProfile -File tools/game.ps1 stop >/dev/null; echo "$name done $(date +%T)"
