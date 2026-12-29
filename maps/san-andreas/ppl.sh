# people.py [study], install the pack, start the game; stops at the first thing that fails
export PYTHONPATH=D:/VC2VI/pylib; cd /d/SADLC/tools
pwsh -NoProfile -File /d/VDLC/ngame.ps1 stop | tail -1
timeout 400 python people.py $1 > /d/SADLC/work/people.txt 2>&1 || { tail -5 /d/SADLC/work/people.txt; echo "NOT BUILT"; exit 1; }
tail -2 /d/SADLC/work/people.txt | cut -c1-300; I="$GTAVI/pack/sa_people"; mkdir -p "$I/data/ttdb/peds"; cp /d/SADLC/out/sa_people.rpf "$I/" && cp /d/SADLC/out/sa_people_*.ttpf "$I/data/ttdb/peds/" || exit 1
cd /d/VDLC; rm -f mods/vdlc_do.txt mods/o.tmp; touch mods/vdlc_packs.txt; unset VDLC_HOME; (bash try.sh 5 > run/try.txt 2>&1 &)
for i in $(seq 1 27); do sleep 3; [ mods/vdlc.log -nt mods/vdlc_packs.txt ] && grep -q "the game starts at\|own camera" mods/vdlc.log && break; done
tail -1 mods/vdlc.log | cut -c1-140; pwsh -NoProfile -File ngame.ps1 state | tail -1
