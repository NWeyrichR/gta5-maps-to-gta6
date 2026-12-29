# repop.sh: people's data again (pop.py), then the pack; nothing of ground, roads and scenes
cd /d/SADLC/tools; export PYTHONPATH="D:/VC2VI/pylib;D:/VDLC/ext/v2vi" OPENRAGE_GTA6_EXE=${GTA6_EXE:-$GTAVI/game_scarlett_master.exe}
python pop.py 2>&1 | tail -4 | cut -c1-300; python life.py nonav nopaths 2>&1 | tail -1
