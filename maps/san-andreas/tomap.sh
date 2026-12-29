cd /d/SADLC/tools; export PYTHONPATH=D:/VC2VI/pylib; if [ "$1" != pack ]; then python pausemap.py | tail -5; fi; python whole.py pack 2>&1 | tail -1; G=$GTAVI/pack/sa_map/sa_map.rpf; cp /d/SADLC/out/sa_map.rpf $G && cmp /d/SADLC/out/sa_map.rpf $G && echo equal || exit 1
cd /d/VDLC; unset VDLC_HOME; bash try.sh 5; bash look2.sh
