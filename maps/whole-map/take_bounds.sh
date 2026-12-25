#!/bin/bash
# take_bounds.sh: the tiles that redo_bounds.sh built (out/vb_new) take their places in out/vb and in the stream folder. Game closed. The old ones go to out/old_vb_<time>
cd /d/GTAV; tasklist | grep -qi "^vodka.exe" && { echo game is open; exit 1; }
O=out/old_vb_$(date +%s); mkdir -p $O/zbn $O/split; n=0
while read t; do t=${t%$'\r'}; [ -n "$t" ] || continue; z=vc2vi_vb_${t/_-/_m}.zbn; [ -s out/vb_new/zbn/$z ] && [ -s out/vb_new/$t.box ] || { echo missing $t; exit 1; }
 mv out/vb/zbn/$z $O/zbn/ 2>/dev/null; mv out/vb/$t.box $O/ 2>/dev/null; mv out/vb/split/$t.npy $O/split/ 2>/dev/null
 mv out/vb_new/zbn/$z out/vb/zbn/; cp out/vb_new/$t.box out/vb/; ln -f out/vb_new/split/$t.npy out/vb/split/$t.npy; ln -f out/vb/zbn/$z out/vb/on/$z; n=$((n+1)); done < out/vb_new/changed.txt
python - <<'P' || exit 1
import os,re
L=[]
for f in sorted(os.listdir('out/vb/on')): a,b=re.match(r'vc2vi_vb_(-?\d+)_m(\d+)',f).groups(); L.append(f[:-4]+' '+open(f'out/vb/{a}_-{b}.box').read().strip())
assert L and all(len(l.split())==7 for l in L); open('out/phase_beach/vc2vi_static.txt','w',newline='\n').write('\n'.join(L)+'\n'); print('static list',len(L))
P
bash out/stream_only.sh || exit 1; cp out/phase_beach/vc2vi_static.txt "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_static.txt"; echo "TAKEN $n, old ones in $O"
