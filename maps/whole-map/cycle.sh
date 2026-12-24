#!/bin/bash
# cycle.sh x y z: closes my game session, installs the plugin that was just built, starts the game (background task of its own: run_caught.sh), goes to the place, waits for the logs
V="/c/Users/nic/Desktop/vodka v0.4.13"
pwsh -NoProfile -File /d/SANDY/tools/game.ps1 stop | tail -1; sleep 6
if tasklist | grep -qi "^vodka.exe"; then echo STILL RUNNING; exit 1; fi
cp --remove-destination /d/VC2VI/plugin/target/release/vc2vi_map.dll "$V/plugins/vc2vi_map.asi"; rm -f "$V/plugins/vc2vi_reads.log" "$V"/scripts/zz_*
(bash /d/SANDY/tools/run_caught.sh 3000 > /d/GTAV/out/cycle_game.txt 2>&1 &)
sleep 60; for k in $(seq 1 90); do grep -aq "vc2vi: ground" "$V/vise.log" && break; sleep 3; done; sleep 30
bash /d/GTAV/tools/put.sh "$1" "$2" "$3"; sleep 14; tail -3 /d/GTAV/out/cycle_game.txt
