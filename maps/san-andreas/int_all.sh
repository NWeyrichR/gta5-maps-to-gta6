# int_all.sh: the rooms from start to pack (about 6 min; the game must be closed), the doors' and the portals' lists for the plugin, and the pack goes where the game takes it from
export PYTHONPATH="D:/VC2VI/pylib;D:/VDLC/ext/v2vi" OPENRAGE_GTA6_EXE=$GTAVI/game_scarlett_master.exe; cd /d/SADLC/tools; R=/d/VDLC/run
python -u interiors.py models 7 > $R/i1.txt 2>&1 && python -u interiors.py world > $R/i2.txt 2>&1 || { tail -5 $R/i1.txt $R/i2.txt; exit 1; }
python -u portal.py > $R/i4.txt 2>&1 & python -u interiors.py pack > $R/i3.txt 2>&1 || { tail -5 $R/i3.txt; exit 1; }; wait
cp /d/SADLC/out/sa_int.rpf $GTAVI/pack/sa_int/sa_int.rpf; tail -1 $R/i1.txt; tail -1 $R/i2.txt; tail -1 $R/i3.txt; cut -c1-200 $R/i4.txt
