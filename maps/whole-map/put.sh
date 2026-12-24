#!/bin/bash
# put.sh x y z [picture]: puts the player there in the running game, waits 12 s, takes a picture
V="/c/Users/nic/Desktop/vodka v0.4.13"
cat > "$V/scripts/zz_put.luau" <<L
local n = 0
vise.on_tick(function() n += 1 if n == 5 then vise.native.call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", vise.native.call("PLAYER::PLAYER_PED_ID", "->h"), $1, $2, $3, false, false, false, 0.0) vise.log("put: done") end end)
L
sleep 12; rm -f "$V/scripts/zz_put.luau"; pwsh -NoProfile -File /d/SANDY/tools/game.ps1 shot "D:/SANDY/out/look/${4:-put}.png" | tail -1
