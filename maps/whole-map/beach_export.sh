#!/bin/bash
# beach.sh: the four parts, two at a time (four at once ran out of memory on 16 GB); a part starts only with 5 GB free; finished parts are kept; notes the lowest free memory
cd /d/GTAV
free() { awk '/MemFree/{print int($2/1024)}' /proc/meminfo; }
one() { tail -n 1 extract/beach$1.log 2>/dev/null | grep -q "^entities" && { echo "beach$1 is there"; return; }; for k in $(seq 1 120); do [ $(free) -gt 5000 ] && break; sleep 5; done; bash tools/export_part.sh beach $1; }
(low=99999; while :; do m=$(free); [ $m -lt $low ] && { low=$m; echo $low > out/beach_low.txt; }; sleep 2; done) & W=$!
(one 0; one 2) & A=$!; sleep 25; (one 1; one 3) & B=$!; wait $A $B; kill $W
echo BEACH EXPORTED $(date +%T) lowest free $(cat out/beach_low.txt) MB; for i in 0 1 2 3; do ls extract/beach$i/tiles | grep -c txt; done; df -h /d | tail -1
