#!/bin/bash
# corners.sh "x,y ...": hangs the player at each point for 80 s (death takes about 62 s; shorter tests lie) and says whether the far-away death comes
V="/c/Users/nic/Desktop/vodka v0.4.13"
for p in $1; do IFS=, read x y <<< "$p"; n=$(grep -ac "vc2vi: health 0" "$V/vise.log")
  bash /d/VC2VI/tools/goto.sh $x $y 110 0 /d/VC2VI/out/corner_${x}_$y.jpg >/dev/null || { echo "goto failed"; exit 1; }
  T0=$(date +%s); r=safe
  while [ $(( $(date +%s)-T0 )) -lt 80 ]; do [ $(grep -ac "vc2vi: health 0" "$V/vise.log") != $n ] && { r=DEAD; break; }; tasklist //FI "IMAGENAME eq vodka.exe" | grep -q vodka.exe || { echo EXIT; exit 2; }; sleep 1; done
  echo "$x $y $r $(( $(date +%s)-T0 ))s"; [ $r = DEAD ] && sleep 14
done
exit 0
