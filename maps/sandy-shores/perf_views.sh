#!/bin/bash
# perf_views.sh: 14 s at each place, then the frame rate, video memory and a picture (out/look/perf<n>.jpg)
V="/c/Users/nic/Desktop/vodka v0.4.13"; cd /d/SANDY; n=0
for p in "$@"; do n=$((n+1)); set -- $p; echo "return" > /dev/null
cat > "$V/scripts/vc2vi_pv.luau" <<L
local t = 0
vise.on_tick(function() t += 1
    if t ~= 1 then return end
    local _, me = pcall(vise.native.call, "PLAYER::PLAYER_PED_ID", "->h")
    pcall(vise.native.call, "ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, $1, $2, $3, false, false, false, 0.0)
    pcall(vise.native.call, "ENTITY::SET_ENTITY_HEADING", "h,f32->", me, $4)
end)
L
sleep 14; f=""; for i in 1 2 3 4 5; do f="$f $(powershell -NoProfile -Command "(Get-Process vodka).MainWindowTitle" | grep -oE "[0-9]+ fps" | cut -d' ' -f1)"; sleep 0.6; done
echo "$1 $2: fps$f, vram $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader), $(pwsh -NoProfile -File tools/game.ps1 state | grep -o 'ram=.*')"; pwsh -NoProfile -File tools/game.ps1 shot D:/SANDY/out/look/perf$n.jpg >/dev/null; done; rm "$V/scripts/vc2vi_pv.luau"
