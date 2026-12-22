#!/bin/bash
# run_game.sh: install tiles + map + script, start the game, continue the save; returns at "probe ready"
cd /d/VC2VI; V="/c/Users/nic/Desktop/vodka v0.4.13"; T=tools/game.ps1
bash tools/install.sh || exit 1
[ -f "$V/vise.log" ] && mv "$V/vise.log" out/vise_prev.log
pwsh -NoProfile -File $T start | tee out/start.txt; grep -q started out/start.txt || exit 1
bash tools/wait_game.sh 40 "luau directory watch active" 2>/dev/null; [ $? = 2 ] && exit 2
end=$(( $(date +%s) + 60 ))
while [ $(date +%s) -lt $end ]; do pwsh -NoProfile -File $T enter; bash tools/wait_game.sh 5 "vc2vi: probe ready" && exit 0; [ $? = 2 ] && exit 2; done; exit 1
