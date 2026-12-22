#!/bin/bash
# walker.sh prefix: goes next to a walker of the traffic script and takes 6 pictures all round (sheet in out/look/B.jpg)
cd /d/VC2VI; V="/c/Users/nic/Desktop/vodka v0.4.13"
set -- "$1" $(grep npcs "$V/vise.log" | tail -1 | grep -oE 'walk [0-9]+ [0-9]+' | head -1); echo "$3 $4"
Z=$(python -c "
import re,math
R=[tuple(map(float,m)) for m in re.findall(r'\{ ([\d.]+), ([\d.]+), ([\d.]+) \}',open('D:/VC2VI/out/phase1/vc2vi_npcs.luau').read())]
print(round(min(R,key=lambda q:math.dist(q[:2],($3,$4)))[2]+2))")
bash tools/goto.sh $3 $(($4+3)) $Z 180 $1x.jpg; pwsh -NoProfile -File tools/game.ps1 turn 0,300; pwsh -NoProfile -File tools/game.ps1 pan "6,5300,$1"
python tools/sheet6.py D:/VC2VI/out/look/B.jpg $1{0,1,2,3,4,5}.jpg
