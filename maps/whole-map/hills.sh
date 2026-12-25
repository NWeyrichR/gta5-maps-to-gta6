#!/bin/bash
# hills.sh: the three hill districts one after the other, each to the installed map. Waits for the check of the new split first. Finished parts are compressed by Windows (compact), which a reader does not notice
cd /d/GTAV || exit 1; for i in $(seq 1 60); do grep -qE "^files|rror" out/split_test.log && break; sleep 10; done
grep -qE "^files .* only one 0 different 0$" out/split_test.log || { echo "STOPPED: split differs"; exit 1; }
squeeze() { for a in "$@"; do for d in extract/$a[0-9]/tiles; do [ -d $d ] && MSYS2_ARG_CONV_EXCL='*' nice -n 15 compact /c "/s:$(cygpath -w $PWD/$d)" /i /q /exe:xpress8k > /dev/null 2>&1; done; done; echo "compressed $* $(date +%T) $(df -h /d | tail -1 | awk '{print $4}') free"; }
for i in 1 2 3; do [ $i = 1 ] && P=7; [ $i = 2 ] && P=9; [ $i = 3 ] && P=9
  grep -q "AREA FINISHED" out/whole_hills$i.log 2>/dev/null && continue
  [ $i = 1 ] || [ -e out/squeezed_$i ] || squeeze hills$((i-1))
  [ -e out/squeezed_$i ] || { [ $i = 2 ] && squeeze beach west mid; [ $i = 3 ] && squeeze south east; touch out/squeezed_$i; }
  JOBS=3 BOX="-3300,-3650,2700,3300" bash tools/whole_area.sh hills$i $P > out/whole_hills$i.log 2>&1; grep -E "STOPPED|AREA FINISHED|NO ROOM" out/whole_hills$i.log; grep -q "AREA FINISHED" out/whole_hills$i.log || exit 1; done
echo HILLS DONE $(date +%T)
