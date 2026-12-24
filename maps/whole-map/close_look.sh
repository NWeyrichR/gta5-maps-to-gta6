#!/bin/bash
# close_look.sh <sheet name> (PLACES: other places, names one two three four; WIDE=1: whole pictures, smaller): four close pictures in the centre in full size (asphalt, shop windows) -> D:/SANDY/out/look/<name>.png. The game has to run
cd /d/GTAV; V="/c/Users/nic/Desktop/vodka v0.4.13"; python - <<'P'
s=open('D:/GTAV/out/close_tour.luau',encoding='utf8').read();i=s.index('local P = {');j=s.index('local WAIT')
import os
s=s[:i]+(os.environ.get('PLACES') and 'local P = {'+os.environ['PLACES']+'}\n' or '''local P = {
    { "one", 2500, -632, 32, 2494, -632, 32.0, 2490, -632, 30.4 },
    { "two", 2434, -628, 32, 2440, -640, 31.8, 2443, -643, 30.2 },
    { "three", 2530, -760, 31, 2524, -756, 31.4, 2517, -752, 31.4 },
    { "four", 2554, -701, 32, 2554, -701, 31.6, 2556, -699, 29.8 },
}
''')+s[j:].replace('local WAIT = 1500','local WAIT = 700').replace('WAIT - 300','WAIT - 150')
open('C:/Users/nic/Desktop/vodka v0.4.13/scripts/zz_close.luau','w',encoding='utf8',newline='\n').write(s)
P
n0=$(wc -l < "$V/vise.log"); seen=""; rm -f /d/SANDY/out/look/full_*.png; for k in $(seq 1 80); do r=$(tail -n +$n0 "$V/vise.log" | grep -a "tour: ready" | tail -1 | awk '{print $4}'); if [ -n "$r" ] && [ "$r" != "$seen" ]; then seen=$r; pwsh -NoProfile -File tools/shot_full.ps1 D:/SANDY/out/look/full_$r.png; fi; [ "$seen" = four ] && break; sleep 1; done; rm -f "$V/scripts/zz_close.luau"
python - $1 <<'P'
import sys,os;sys.path.insert(0,'D:/VC2VI/pylib');from PIL import Image
w=Image.new('RGB',(1600,1200))
for k,n in enumerate(('one','two','three','four')):
    f=f'D:/SANDY/out/look/full_{n}.png'
    if os.path.exists(f): a=Image.open(f).convert('RGB');W,H=a.size;w.paste(a.resize((800,450)) if os.environ.get('WIDE') else a.crop((W//2-400,H//2-300,W//2+400,H//2+300)),((k%2)*800,(k//2)*600))
w.save(f'D:/SANDY/out/look/{sys.argv[1]}.png')
P
