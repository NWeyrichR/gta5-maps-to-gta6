#!/bin/bash
# data.sh: collision, props, plants and rocks of the beach (GTA V coordinates), two exports at a time, each only with 5 GB free
cd /d/GTAV; G="D:/SteamLibrary/steamapps/common/Grand Theft Auto V Enhanced"; X=/d/VC2VI/tools/cwx/bin9/cwx.exe; M=@D:/GTAV/extract/props/maps.txt; BOX="${BOX:--3000,-2850,650,1050}"; BOX="${BOX/#-3300,/-3900,}"; O=D:/GTAV/extract
T=/e/Temp/claude/9519414f725d5b3e/d0e42442-7282-4ae9-bc3b-a5d0765725ea/tasks/buhby7ty1.output; for k in $(seq 1 360); do grep -q "POOL DONE" $T && break; grep -qE "DIED|NOT DONE" $T && { echo TEXTURES FAILED; exit 1; }; sleep 5; done
room() { for k in $(seq 1 120); do [ $(awk '/MemFree/{print int($2/1024)}' /proc/meminfo) -gt 5000 ] && return; sleep 5; done; }
run() { n=$1; shift; room; nice -n 10 "$@" > out/$n.log 2>&1; echo "$n exit $? $(tail -n 1 out/$n.log | cut -c1-120) $(date +%T)"; }
( run bounds $X bounds "$G" "$BOX" $O/bounds/north.bin
  CWX_PROPS='^prop_rock_' run rocks $X world2 "$G" "$M" $O/rocks zzz hd ) &
( sleep 20; run propbounds $X propbounds "$G" "$M" "$BOX" $O/bounds/props.bin
  CWX_PROPS='^(prop_(bush|tree|plant|grass|weed|skunk|creosote|w_r_cedar|rus_olive|agave|aloevera|cactus|joshua|palm|fan_palm|fern|veg_|log_|coral)|test_tree)' run plants $X world2 "$G" "$M" $O/plants zzz hd
  CWX_PROPS='^prop_(?!bush|tree|plant|grass|coral|weed|skunk|creosote|w_r_cedar|rus_olive|agave|aloevera|cactus|joshua|palm|fern|log_|rock)' run props $X world2 "$G" "$M" $O/props zzz hd ) &
wait; for f in bounds/north.bin bounds/props.bin props/props.txt plants/props.txt rocks/props.txt; do echo "$f $(stat -c %s extract/$f)"; done; echo DATA DONE $(date +%T)
