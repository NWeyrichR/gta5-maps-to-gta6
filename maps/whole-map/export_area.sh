#!/bin/bash
# export_area.sh <area> <parts>: the parts of an area, two at a time; a part starts only with 5 GB of memory free; finished parts are kept; then the far models. Stops with less than 40 GB on D:
cd /d/GTAV; A=$1; N=$2
free() { awk '/MemFree/{print int($2/1024)}' /proc/meminfo; }
room() { [ $(df -BG --output=avail /d | tail -1 | tr -dc 0-9) -gt 40 ]; }
one() { tail -n 1 extract/$A$1.log 2>/dev/null | grep -q "^entities" && { echo "$A$1 is there"; return; }; room || { echo "NO ROOM for $A$1"; return; }; for k in $(seq 1 120); do [ $(free) -gt 5000 ] && break; sleep 5; done; bash tools/export_part.sh $A $1; }
(for i in $(seq 0 2 $((N-1))); do one $i; done) & P=$!; sleep 25; (for i in $(seq 1 2 $((N-1))); do one $i; done) & Q=$!; wait $P $Q
for k in lod slod; do tail -n 1 extract/${A}_$k.log 2>/dev/null | grep -q "^entities" || bash tools/export_part.sh $A all $k; done
echo AREA EXPORTED $(date +%T); for i in $(seq 0 $((N-1))); do echo "$A$i $(tail -n 1 extract/$A$i.log)"; done; df -h /d | tail -1
