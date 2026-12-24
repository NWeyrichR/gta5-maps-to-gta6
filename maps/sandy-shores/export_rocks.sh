#!/bin/bash
# export_rocks.sh: GTA V's loose rocks of the area, each model once, and where every one stands (position, turn, size) -> extract/rocks/props.txt
cd /d/SANDY || exit 1
CWX_PROPS='^prop_rock_' nice -n 19 /d/VC2VI/tools/cwx/bin7/cwx.exe world2 "D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced" "@D:/SANDY/extract/props/maps.txt" D:/SANDY/extract/rocks zzz hd > out/rocks_export.log 2>&1
echo "ROCKS DONE $(date +%T)" >> out/rocks_export.log
