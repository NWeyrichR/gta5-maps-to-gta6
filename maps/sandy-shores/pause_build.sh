#!/bin/bash
# pause_build.sh: while the game is open no new tile is started (those under way finish); goes on when it is closed; ends with the build
cd /d/SANDY || exit 1; was=0; x=$1
while kill -0 $x 2>/dev/null; do
  if tasklist //FI "IMAGENAME eq vodka.exe" 2>/dev/null | grep -qi vodka.exe || tasklist 2>/dev/null | grep -qiE "^GTA"; then [ $was = 0 ] && { kill -STOP $x; was=1; echo "paused $(date +%T)"; }
  else [ $was = 1 ] && { kill -CONT $x; was=0; echo "goes on $(date +%T)"; }; fi; sleep 5
done; echo "build over $(date +%T)"
