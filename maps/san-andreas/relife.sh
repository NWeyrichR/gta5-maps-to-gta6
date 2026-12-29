# relife.sh: scenes, areas, parked vehicles, then the pack of the people's life (about 6 min); the game may stay open
cd /d/SADLC/tools; export PYTHONPATH="D:/VC2VI/pylib;D:/VDLC/ext/v2vi" OPENRAGE_GTA6_EXE=$GTAVI/game_scarlett_master.exe
[ -n "$POP" ] && python pop.py 2>&1 | tail -4 | cut -c1-300        # POP=1: the kinds of people and their zones first
python scenery.py 2>&1 | grep -a "parked cars:\|maps of\|Error\|files;" | cut -c1-900
python life.py nonav 2>&1 | tail -2; ls -la /d/SADLC/out/sa_life.rpf | cut -c25-
