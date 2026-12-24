#!/bin/bash
# tex.sh: after cut_list: new cut-outs keep their coverage, placeholders repainted, HD copies joined (the north's as hard links, never written to), then the pools
cd /d/GTAV
xargs -a out/cut_all.txt -P 5 -n 6 nice -n 10 python tools/fix_alpha.py > out/alpha_n.txt 2>&1; echo "alpha errors $(grep -c Error out/alpha_n.txt) $(date +%T)"
[ "$(grep -c Error out/alpha_n.txt)" = 0 ] && mv out/cut_new.txt out/cut_done.txt
python tools/fix_magenta.py
for k in $(seq 1 240); do grep -q "larger than ours" out/hitex.log && break; tasklist | grep -qi "^cwx.exe" || { sleep 5; grep -q "larger than ours" out/hitex.log || { echo HD EXPORT DIED; exit 1; }; }; sleep 5; done
grep -q "larger than ours" out/hitex.log || { echo HD EXPORT NOT DONE; exit 1; }; tail -1 out/hitex.log
python - <<'P' || exit 1
import os
O='D:/GTAV/extract/hitex/';os.makedirs(O,exist_ok=True);have={}
for r in ('D:/SANDY/extract/hitex/','D:/GTAV/extract/hitex_new/'):
    for l in open(r+'textures.txt'):
        n=l.split()[0]
        if n in have or not os.path.exists(r+n+'.bin'): continue
        have[n]=l
        if not os.path.exists(O+n+'.bin'): os.link(r+n+'.bin',O+n+'.bin')
open(O+'textures.txt','w').writelines(have.values());print('HD copies',len(have))
P
nice -n 10 python tools/make_pool.py > out/pool.log 2>&1; tail -6 out/pool.log | cut -c1-300; ls -la out/pool | awk '{print $5,$9}'; echo POOL DONE $(date +%T)
