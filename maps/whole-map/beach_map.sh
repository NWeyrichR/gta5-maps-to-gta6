#!/bin/bash
# beach_map.sh <file with FAR ALL DONE>: static list, types, map files, checks, stream folder. Touches nothing of the game.
cd /d/GTAV; [ -n "$1" ] && { for k in $(seq 1 1400); do grep -qE "FAR ALL DONE|TOO LONG" "$1" && break; sleep 5; done; grep -q "FAR ALL DONE" "$1" || { echo NOT READY; exit 1; }; }
stop() { echo "STOPPED: $*"; exit 1; }
mkdir -p out/vb/on out/zft out/lights stream; for f in out/vb/zbn/*.zbn; do ln -f $f out/vb/on/; done
python - <<'P' || stop static
import glob,os,re
L=[]
for f in sorted(os.listdir('out/vb/on')): a,b=re.match(r'vc2vi_vb_(-?\d+)_m(\d+)',f).groups(); L.append(f[:-4]+' '+open(f'out/vb/{a}_-{b}.box').read().strip())
assert L and all(len(l.split())==7 for l in L); open('out/phase_beach/vc2vi_static.txt','w',newline='\n').write('\n'.join(L)+'\n'); print('static list',len(L),L[0])
P
bash tools/make_types.sh out/ny/vc2vi_ss out/ny/tiles 2>&1 | tail -2; bash tools/make_types.sh out/ny/vc2vi_sd out/ny/detail 2>&1 | tail -2; ZLOD=12000 bash tools/make_types.sh out/far/vc2vi_sar out/far/zdr 2>&1 | tail -2
python tools/make_vi_types.py || stop vi types
PROPS=1 VC2VI_VEG=all COVER=0 python tools/gen_map.py | tail -9; [ ${PIPESTATUS[0]} = 0 ] || stop gen_map
python tools/check_end.py out/ny/tiles out/ny/detail out/far/zdr | grep -v "CRASH FILE"; [ ${PIPESTATUS[0]} = 0 ] || stop "a file points past its end"
sed '/^pwsh/,$d' tools/install.sh > out/stream_only.sh; bash out/stream_only.sh || stop stream
echo BEACH MAP DONE $(date +%T); df -h /d | tail -1
