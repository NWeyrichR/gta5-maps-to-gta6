#!/bin/bash
# bisect the deadly border on the line A(3100 2750, safe) -> B(5600 4250, deadly at 49 s)
V="/c/Users/nic/Desktop/vodka v0.4.13"; lo=0; hi=100; n=$(grep -c "health 0" "$V/vise.log")
for k in 1 2 3 4; do
  t=$(( (lo+hi)/2 )); x=$(( 3100 + 25*t )); y=$(( 2750 + 15*t ))
  bash /d/VC2VI/tools/goto.sh $x $y 100 0 /d/VC2VI/out/edge_$t.jpg >/dev/null || { echo "goto failed"; exit 1; }
  T0=$(date +%s); r=safe
  while [ $(( $(date +%s)-T0 )) -lt 56 ]; do m=$(grep -c "health 0" "$V/vise.log"); [ $m != $n ] && { r=dead; n=$m; break; }; tasklist //FI "IMAGENAME eq vodka.exe" | grep -q vodka.exe || { echo EXIT; exit 2; }; sleep 1; done
  echo "$x $y $r $(( $(date +%s)-T0 ))s"
  if [ $r = dead ]; then hi=$t; sleep 12; else lo=$t; fi
done
