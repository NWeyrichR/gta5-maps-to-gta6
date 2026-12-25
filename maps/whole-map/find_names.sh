#!/bin/bash
# find_names.sh <number of regions>: file names for the first chains of out/chains.txt -> out/names/<key> ("key name"). What is there is kept, so it can be cut and started again
cd /d/GTAV; mkdir -p out/names; X=/d/VC2VI/tools/namefor/target/release/namefor.exe
awk '{print $1,$5,$9}' out/chains_ok.txt > out/names/order.txt
while read -r k n; do [ -s out/names/$k ] || printf '%s %s\n' "$k" "$n" > out/names/$k; done < out/map_names.txt
head -$1 out/names/order.txt | tr ' ' '\n' | xargs -P 2 -I{} sh -c 'cd /d/GTAV/out/names; [ -s {} ] || { nice -n 15 '$X' {} > {}.tmp && mv {}.tmp {}; }'
echo NAMES DONE $(date +%T) $(head -$1 out/names/order.txt | tr ' ' '\n' | while read k; do [ -s out/names/$k ] && echo; done | wc -l)
