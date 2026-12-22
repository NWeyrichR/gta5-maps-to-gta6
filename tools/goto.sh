#!/bin/bash
# goto.sh x y z heading out.jpg: hot-loads a one-shot script that hangs the player there, then takes a picture
V="/c/Users/nic/Desktop/vodka v0.4.13"; id=$RANDOM
cat > /tmp/vv.luau <<L
local t = 0
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
vise.on_tick(function()
    t += 1
    if t > 90 then return end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 1 then
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, false)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, $1.0, $2.0, $3.0, false, false, false, 0.0)
        call("ENTITY::SET_ENTITY_HEADING", "h,f32->", me, $4.0)
    elseif t == 3 then
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true)
    elseif t == 90 then
        vise.log("vc2vi_view: $id ready")
    end
end)
L
cp /tmp/vv.luau "$V/scripts/vc2vi_view.luau"
bash /d/VC2VI/tools/wait_game.sh 12 "vc2vi_view: $id ready" || exit 1
pwsh -NoProfile -File /d/VC2VI/tools/game.ps1 shot "$5" 
