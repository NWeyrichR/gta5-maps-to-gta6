#!/bin/bash
# drop_test.sh "x,y,name x,y,name ...": drops the player from z 85 at each point and prints where they stop
V="/c/Users/nic/Desktop/vodka v0.4.13"; P=""; for a in $1; do IFS=, read x y n <<< "$a"; P="$P{$x,$y,\"$n\"},"; done; id=$RANDOM
cat > /tmp/dg.luau <<L
local t, k, last = 0, 1, 0
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local P = { $P }
vise.on_tick(function()
    if k > #P then return end
    t += 1
    local p = P[k]
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 1 then
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, false)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, p[1], p[2], 125.0, false, false, false, 0.0)
    elseif t % 20 == 0 then
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        if t >= 60 and (z < 30 or math.abs(z - last) < 0.02 or t > 700) then
            vise.log(string.format("dg$id: %s %s at %.1f %.1f %.2f (t %d)", p[3], z < 30 and "FELL THROUGH" or "stands", x, y, z, t))
            t = 0; k += 1
            if k > #P then vise.log("dg$id: done") end
        end
        last = z
    end
end)
L
cp /tmp/dg.luau "$V/scripts/vc2vi_dg.luau"; for i in $(seq 1 70); do grep -aq "dg$id: done" "$V/vise.log" && break; sleep 1; done; grep -a "dg$id:" "$V/vise.log" | cut -c8-110
