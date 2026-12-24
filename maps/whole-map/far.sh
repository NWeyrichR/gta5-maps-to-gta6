#!/bin/bash
# far.sh <file with FAR EXPORT DONE> <file with the tiles' REMASTER DONE>: collision of the beach, then its far versions. Each step waits for the one before, so that memory and disk are not shared.
cd /d/GTAV; F=$1; B=$2; R=D:/GTAV
for k in $(seq 1 720); do grep -q "FAR EXPORT DONE" $F && grep -q "^check exit" $B && break; sleep 5; done
grep -q "FAR EXPORT DONE" $F && grep -q "^check exit 0" $B || { echo WAITED TOO LONG OR TILES BAD; exit 1; }
PROPS=1 python tools/v_bound.py split 2>&1 | tail -4
ls out/vb/split | sed 's/.npy//' | PROPS=1 xargs -P 5 -n 6 nice -n 10 python tools/v_bound.py build > out/vb.log 2>&1; echo "COLLISION $(ls out/vb/zbn | wc -l) of $(ls out/vb/split | wc -l) errors $(grep -ciE 'error|traceback' out/vb.log) $(date +%T)"
python - <<'P' > out/cut_far.txt
import os,sys
A='D:/GTAV/extract/all/tex/';O='D:/GTAV/extract/far/tex/';have={}
for d in (A,'D:/GTAV/extract/beach_lod/tex/','D:/GTAV/extract/beach_slod/tex/'):   # what the tiles have comes first: it is finished, and shared with the north, so nothing writes to it again
    for l in open(d+'textures.txt'):
        q=l.split()
        if q[0] in have or not os.path.exists(d+q[0]+'.bin'): continue
        b=8 if q[4] in('71','80') else 16;z=os.path.getsize(d+q[0]+'.bin')
        while q[4] in('71','77','80','83') and int(q[1])>8 and 0<z<max(1,(int(q[1])+3)//4)*max(1,(int(q[2])+3)//4)*b: q[1]=str(int(q[1])//2);q[2]=str(int(q[2])//2)
        have[q[0]]=' '.join(q)+'\n'
        if not os.path.exists(O+q[0]+'.bin'): os.link(d+q[0]+'.bin',O+q[0]+'.bin')
        if d!=A and q[4]=='77': print(','.join(q[:4]))
open(O+'textures.txt','w').writelines(have.values());print(len(have),'far textures',file=sys.stderr)
P
echo "new far cut-outs $(wc -l < out/cut_far.txt)"; tr -d '\r' < out/cut_far.txt | xargs -r -P 5 -n 6 nice -n 10 python tools/fix_alpha.py > out/alpha_far.txt 2>&1; grep -c Error out/alpha_far.txt
nice -n 10 python tools/make_far.py beach; wc -l < out/far/list.txt; mkdir -p out/far/zdr out/far/logs
JOBS=4 bash tools/build_far.sh; python tools/check_end.py out/far/zdr > out/check_far.txt 2>&1; echo "far check exit $?"; echo FAR ALL DONE $(date +%T)
