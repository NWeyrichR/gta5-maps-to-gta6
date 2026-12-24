#!/bin/bash
# export_part.sh hd|lod|slod <part>: one part of the export. hd 0-4: Sandy Shores, hd 5-8: the north (Paleto Bay); lod/slod 0-3: mesh.txt of the wide ring. Never deletes a folder.
# CWX_RAMP: the Alamo Sea is at 30 m and the ocean at 0, so the land rises 30 m between them, in the mountains.
set -u; cd /d/SANDY || exit 1; kind=$1; part=$2; out="extract/${kind}${part}"; list="extract/maps${part}.txt"
case "$kind$part" in hd[0-4]) export CWX_BOX=-500,3100,2700,5300 CWX_TILES=14,-30,28,-21;; hd[5-8]) export CWX_BOX=-1400,4800,3000,8000 CWX_TILES=11,-20,28,-9;;
 lod*|slod*) export CWX_BOX=-2000,2200,3800,8200; list="extract/mapsl${part}.txt";; *) exit 1;; esac
export CWX_SHIFT=3200,-9200,-2 CWX_RAMP=5300,5950,30; [ -e "$out" ] && mv "$out" "out/old_${kind}${part}_$(date +%s)"; mkdir -p "$out"
tools/cwx/bin2/cwx.exe world2 "D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced" "@$list" "$out" zzz "$kind" > "extract/${kind}${part}.log" 2>&1
echo "$kind $part: $(tail -n 1 "extract/${kind}${part}.log")"
