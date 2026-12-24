#!/bin/bash
# redo_bounds.sh: collision again into out/vb_new, compared with out/vb triangle by triangle; only tiles that differ are built. Nothing of out/vb is touched
set -o pipefail; cd /d/GTAV; [ -e out/vb_new ] && mv out/vb_new out/old_vb_new_$(date +%s)   # its files are hard links of the installed ones: never write into them
export PROPS=1 VB=D:/GTAV/out/vb_new/; mkdir -p out/vb_new/split
python tools/interiors.py && python tools/v_bound.py split || exit 1; echo "split $(date +%T)"
python - <<'E' || exit 1
import sys,glob,os;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
ch=[]
for f in sorted(glob.glob('D:/GTAV/out/vb_new/split/*.npy')):
    n=os.path.basename(f);o='D:/GTAV/out/vb/split/'+n;a=np.load(f);b=np.load(o) if os.path.exists(o) else a[:0]
    if len(a)!=len(b) or a.tobytes()!=b.tobytes(): ch.append(n[:-4]);print(n[:-4],len(b),'->',len(a))
print('gone',[os.path.basename(x) for x in glob.glob('D:/GTAV/out/vb/split/*.npy') if not os.path.exists('D:/GTAV/out/vb_new/split/'+os.path.basename(x))])
open('D:/GTAV/out/vb_new/changed.txt','w',newline='\n').write('\n'.join(ch)+'\n');print(len(ch),'tiles changed')
E
xargs -P 4 -n 3 nice -n 10 python tools/v_bound.py build < out/vb_new/changed.txt > out/vb_new/build.log 2>&1; grep -iE "error|left out" out/vb_new/build.log | head; echo "BUILT $(ls out/vb_new/zbn | wc -l) of $(wc -l < out/vb_new/changed.txt) $(date +%T)"
