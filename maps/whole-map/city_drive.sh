#!/bin/bash
# city_drive.sh: runs city_drive.luau in the running game, one picture per "photo" line -> D:/SANDY/out/drive/<n>.png, and a sheet of all
V="/c/Users/nic/Desktop/vodka v0.4.13"; L="$V/vise.log"; n0=$(wc -l < "$L"); cp "${1:-/d/GTAV/tools/city_drive.luau}" "$V/scripts/zz_drive.luau"; seen=""
for k in $(seq 1 330); do r=$(tail -n +$((n0+1)) "$L" | grep -a "drive: photo" | tail -1 | awk '{print $4}'); [ -n "$r" ] && [ "$r" != "$seen" ] && { seen=$r; pwsh -NoProfile -File /d/SANDY/tools/game.ps1 shot "D:/SANDY/out/drive/$r.png" >/dev/null; }
tail -n +$((n0+1)) "$L" | grep -aq "drive: end" && break; tasklist | grep -qi "^vodka.exe" || { echo GAME CLOSED; break; }; sleep 1; done
rm -f "$V/scripts/zz_drive.luau"; tail -n +$((n0+1)) "$L" | grep -a "drive:" | cut -c1-170
python - <<'P'
import sys,glob,os;sys.path.insert(0,'D:/VC2VI/pylib');from PIL import Image
F=sorted(glob.glob('D:/SANDY/out/drive/[0-9]*.png'),key=lambda f:int(os.path.basename(f)[:-4]));w=Image.new('RGB',(1500,282*((len(F)+2)//3)))
for k,f in enumerate(F): w.paste(Image.open(f).convert('RGB').resize((500,281)),((k%3)*500,(k//3)*282))
w.save('D:/SANDY/out/drive/all.png')
P
