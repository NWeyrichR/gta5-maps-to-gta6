cd /d/SANDY; export BAKE=1 DISTANT=1 MAX_EDGE=1e9 MAX_HALF=1e9 RAD_ADD=9000 MAX_TEX=128
xargs -a out/bake/list.txt -P 7 -L 1 sh -c '[ -f out/bake/zdr/$0.zdr ] || python -I tools/ny_build.py "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res" extract/far $1 $2 out/bake/zdr/$0.zdr --zbase 101 --size $3 --mesh out/far/$0.txt > out/bake/logs/$0.txt 2>&1 || echo "FAIL $0"'
echo BAKED $(ls out/bake/zdr | wc -l) $(du -sm out/bake/zdr | cut -f1)MB old $(du -sm out/far/zdr | cut -f1)MB $(date +%T)
