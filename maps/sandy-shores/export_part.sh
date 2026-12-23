#!/bin/bash
# export_part.sh hd|lod <part>: one part of the export. hd: tiles of the playable area; lod: mesh.txt of the wide ring. Never deletes a folder.
set -u; cd /d/SANDY || exit 1; kind=$1; part=$2; out="extract/${kind}${part}"
case "$kind" in hd) export CWX_BOX=-500,3100,2700,5300 CWX_TILES=14,-30,28,-21;; lod|slod) export CWX_BOX=-1600,2200,3600,6400;; *) exit 1;; esac
export CWX_SHIFT=3200,-9200,-2; [ -e "$out" ] && mv "$out" "out/old_${kind}${part}_$(date +%s)"; mkdir -p "$out"
tools/cwx/bin/cwx.exe world2 "D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced" "@extract/maps${part}.txt" "$out" zzz "$kind" > "extract/${kind}${part}.log" 2>&1
echo "$kind $part: $(tail -n 1 "extract/${kind}${part}.log")"
