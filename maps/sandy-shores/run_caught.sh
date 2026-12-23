#!/bin/bash
# run_caught.sh seconds: starts the game and attaches the crash catcher at once -> out/catch.txt; presses Enter through the menu
cd /d/SANDY; V="/c/Users/nic/Desktop/vodka v0.4.13"; tasklist | grep -i "^vodka.exe" && exit 1
bash tools/start_game.sh > out/start.log 2>&1
(for k in $(seq 1 16); do grep -aq "vc2vi: on at" "$V/vise.log" && break; pwsh -NoProfile -File tools/game.ps1 enter >/dev/null 2>&1; sleep 5; done) &
timeout $(($1+20)) python -u tools/catch.py $1 > out/catch.txt 2>&1; echo CATCHER DONE; grep -A2 LAST out/catch.txt | cut -c1-600; tail -3 "$V/vise.log" | cut -c1-160
