#!/bin/bash
# watch_start.sh: starts the game and takes a picture every 10 s while it loads (out/look/start_<k>.jpg), with the time and the last line of the plugin's log
cd /d/SANDY; V="/c/Users/nic/Desktop/vodka v0.4.13"; : > out/watch.log
(bash tools/start_game.sh; for i in 1 2 3 4; do grep -q "WORLD\|CLOSED" out/start.log || bash tools/start_game.sh wait; done) > out/start.log 2>&1 &
sleep 20; for k in $(seq 1 45); do
  pwsh -NoProfile -File tools/game.ps1 shot "D:/SANDY/out/look/start_$k.jpg" >/dev/null 2>&1
  echo "$k $(date +%T) $(tail -1 "$V/plugins/vc2vi_map.log" | cut -c1-90) | $(grep -a . "$V/vise.log" | tail -1 | cut -c1-120)" >> out/watch.log
  grep -q "WORLD\|CLOSED" out/start.log && break; sleep 8; done
wait
