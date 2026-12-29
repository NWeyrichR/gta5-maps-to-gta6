# roads.sh: the roads again (roadnet.py), then the pack; the game must be closed
cd /d/SADLC/tools; export PYTHONPATH="D:/VC2VI/pylib;D:/VDLC/ext/v2vi;D:/SADLC/tools" OPENRAGE_GTA6_EXE=${GTA6_EXE:-$GTAVI/game_scarlett_master.exe}
rm -f ../work/life/roads/widths.pickle                                 # measured again: the links may have changed
python roadnet.py > ../work/roads.log 2>&1 || { tail -5 ../work/roads.log | cut -c1-400; echo "NOT BUILT"; exit 1; }
grep -v "^zones" ../work/roads.log | cut -c1-500; python life.py nonav 2>&1 | tail -1
