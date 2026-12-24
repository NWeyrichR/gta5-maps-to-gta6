#!/bin/bash
# add_textures.sh <area>: textures of a new area -> extract/all/tex (new names only; files that are there are never written to), HD copies -> extract/hitex, cut-outs repaired, pools and first levels built again.
# The key of a texture depends on its name alone, so tiles that were built before keep working. Game closed.
cd /d/GTAV || exit 1; A=$1; tasklist | grep -qi "^vodka.exe" && { echo "GAME IS OPEN"; exit 1; }
python - $A <<'P' || exit 1
import glob,os,sys
A=sys.argv[1];O='D:/GTAV/extract/all/tex/';have={l.split()[0]:l for l in open(O+'textures.txt')};n0=len(have);new=[]
for d in sorted(glob.glob(f'D:/GTAV/extract/{A}[0-9]/tex')):
    for l in open(d+'/textures.txt'):
        n=l.split()[0]
        if n in have or not os.path.exists(f'{d}/{n}.bin'): continue
        q=l.split();b=8 if q[4] in('71','80') else 16;z=os.path.getsize(f'{d}/{n}.bin')
        while q[4] in('71','77','80','83') and int(q[1])>8 and 0<z<max(1,(int(q[1])+3)//4)*max(1,(int(q[2])+3)//4)*b: q[1]=str(int(q[1])//2);q[2]=str(int(q[2])//2)
        l=' '.join(q)+'\n';have[n]=l;new.append(l)
        if not os.path.exists(O+n+'.bin'): os.link(f'{d}/{n}.bin',O+n+'.bin')
if new or not os.path.exists(f'D:/GTAV/out/tex_new_{A}.txt'): open(f'D:/GTAV/out/tex_new_{A}.txt','w',newline='\n').writelines(' '.join(l.split()[:3])+'\n' for l in new)
t=O+'textures.new';open(t,'w').writelines(have.values());os.replace(t,O+'textures.txt');print('before',n0,'new',len(new),'all',len(have))
P
mkdir -p extract/hitex_$A; nice -n 10 /d/VC2VI/tools/cwx/bin8/cwx.exe hitex "D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced" D:/GTAV/out/tex_new_$A.txt D:/GTAV/extract/hitex_$A > out/hitex_$A.log 2>&1
grep "larger than ours" out/hitex_$A.log || { echo HD EXPORT DIED; tail -3 out/hitex_$A.log; exit 1; }
python tools/cut_list.py all | tr -d '\r' | grep . > out/cut_all.txt; python - $A <<'P' || exit 1
import sys
new={l.split()[0] for l in open(f'D:/GTAV/out/tex_new_{sys.argv[1]}.txt')};bad=[l for l in open('D:/GTAV/out/cut_all.txt') if l.split(',')[0] not in new]
print('cut-outs to repair',sum(1 for _ in open('D:/GTAV/out/cut_all.txt')),'not of this area',len(bad),bad[:3]);sys.exit(1 if bad else 0)
P
xargs -r -a out/cut_all.txt -P 5 -n 6 nice -n 10 python tools/fix_alpha.py > out/alpha_n.txt 2>&1; n=$(grep -c Error out/alpha_n.txt); echo "alpha errors $n"; [ $n = 0 ] && mv out/cut_new.txt out/cut_done.txt || exit 1
python - $A <<'P' || exit 1
import os,sys
O='D:/GTAV/extract/hitex/';R=f'D:/GTAV/extract/hitex_{sys.argv[1]}/';have={l.split()[0]:l for l in open(O+'textures.txt')};k=0
for l in open(R+'textures.txt'):
    n=l.split()[0]
    if n in have or not os.path.exists(R+n+'.bin'): continue
    have[n]=l;k+=1
    if not os.path.exists(O+n+'.bin'): os.link(R+n+'.bin',O+n+'.bin')
open(O+'textures.new','w').writelines(have.values());os.replace(O+'textures.new',O+'textures.txt');print('HD copies',len(have),'new',k)
P
python tools/fix_magenta.py
nice -n 10 python tools/make_pool.py > out/pool.log 2>&1 || { echo POOL FAILED; tail -5 out/pool.log; exit 1; }; tail -6 out/pool.log | cut -c1-300; python tools/make_low.py || exit 1; df -h /d | tail -1; echo POOL DONE $(date +%T)
