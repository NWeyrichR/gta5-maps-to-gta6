#!/bin/bash
# pano.sh x y z hour name "h1 h2 ..." [pitch]: hangs the player there, own camera, one picture per heading (degrees, 0 = north, 90 = west)
V="/c/Users/nic/Desktop/vodka v0.4.13"; cd /d/VC2VI
cat > "$V/scripts/vc2vi_view.luau" <<L
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local H, t, i, cam, t0 = { $(echo $6 | tr ' ' ',') }, 0, 1, nil, 0
local function ms() local _, v = call("MISC::GET_GAME_TIMER", "->i32") return v end
vise.on_tick(function()
    t += 1
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32->", $4, 0, 0)
    if t == 1 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, $1.0, $2.0, $3.0, false, false, false, 0.0) t0 = ms() end
    if t == 3 then call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true) end
    if i <= #H then
        call("ENTITY::SET_ENTITY_HEADING", "h,f32->", me, math.rad(H[i]))
        call("CAMERA::SET_GAMEPLAY_CAM_RELATIVE_HEADING", "f32,f32->", 0.0, 1.0)
        call("CAMERA::SET_GAMEPLAY_CAM_RELATIVE_PITCH", "f32,f32->", ${7:-0}.0, 1.0)
        if ms() - t0 > (i == 1 and 7000 or 3500) then vise.log("vc2vi_view: PANO $5 " .. H[i]) i += 1 t0 = ms() end
    end
end)
L
sleep 6; for h in $6; do n=${n:-$(wc -l < "$V/vise.log")}; for k in $(seq 60); do grep -q "PANO $5 $h\b" "$V/vise.log" && break; sleep 0.2; done; pwsh -NoProfile -File tools/game.ps1 shot D:/VC2VI/out/look/$5_$h.jpg >/dev/null; done
rm -f "$V/scripts/vc2vi_view.luau"
