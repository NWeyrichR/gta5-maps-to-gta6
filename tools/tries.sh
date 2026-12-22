# presses the keys ($1 = key 70,33 or steal) for every GO of out/tries.luau, for $2 seconds
V="/c/Users/nic/Desktop/vodka v0.4.13"; cd /d/VC2VI; end=$((SECONDS+$2)); n=$(wc -l < "$V/vise.log"); [ -n "$3" ] || cp out/tries.luau "$V/scripts/vc2vi_npcs.luau"
last=$(grep -c " GO " "$V/vise.log"); [ -n "$3" ] || last=$(tail -n +$n "$V/vise.log" | grep -c " GO "); s=$n
while [ $SECONDS -lt $end ]; do g=$(tail -n +$s "$V/vise.log" | grep -c "npcs: GO "); if [ "$g" != "${p:-0}" ]; then p=$g; pwsh -NoProfile -File tools/game.ps1 $1 $([ $1 = key ] && echo 70,33) >/dev/null; [ $p = 2 ] && { sleep 2; pwsh -NoProfile -File tools/game.ps1 shot D:/VC2VI/out/look/$1.jpg >/dev/null; }; fi; sleep 0.3; done
tail -n +$s "$V/vise.log" | grep "RESULT\|rror\|reject" | cut -c1-200
