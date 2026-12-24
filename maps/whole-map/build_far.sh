#!/bin/bash
# build_far.sh: far scenery drawables (never culled per meshlet: their centres do not fit the 12-bit field)
cd /d/GTAV; export MAX_EDGE=1e9 MAX_HALF=1e9 RAD_ADD=9000 DISTANT=1 MAX_TEX=128
{ if [ -n "$ONLY" ]; then grep -wF -f "$ONLY" out/far/list.txt; else sort -k5 -n -r out/far/list.txt; fi; } | xargs -P ${JOBS:-8} -L 1 sh -c 'python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/far $1 $2 out/far/zdr/$0.zdr --zbase 101 --size $3 --mesh out/far/$0.txt > out/far/logs/$0.txt 2>&1 || echo "FAIL $0"'
echo FAR DONE $(ls out/far/zdr | wc -l) $(du -sm out/far/zdr | cut -f1)MB
