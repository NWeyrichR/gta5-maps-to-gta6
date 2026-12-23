#!/bin/bash
# run_ground_test.sh: puts the player 4 m above every point of out/ground_points.txt (dry ones) and compares where they come to stand
V="/c/Users/nic/Desktop/vodka v0.4.13"; cd /d/SANDY
{ echo "local P = {"; awk '$3>1.5{printf "{%s,%s,%s},\n",$1,$2,$3}' out/ground_points.txt; cat <<'L'
}
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local k, t, last, bad = 1, 0, 0, 0
vise.on_tick(function()
    if k > #P then return end
    t += 1
    local p = P[k]
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 1 then
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, p[1], p[2], p[3] + 4, false, false, false, 0.0)
    elseif t > 60 and t % 15 == 0 then
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        if (math.abs(z - last) < 0.03 and math.abs(z - p[3] - 4) > 0.2) or t > 2500 then
            local off = z - p[3]
            local far = math.sqrt((x - p[1]) ^ 2 + (y - p[2]) ^ 2)
            local ok = off > -1 and off < 2.5 or far > 1.5 and off > -far * 2
            if not ok then bad += 1 end
            if not ok or t > 600 then vise.log(string.format("vc2vi gt: %s %d %d want %.1f got %.1f moved %.1f after %d", ok and "slow" or "BAD", p[1], p[2], p[3], z, far, t)) end
            t = 0; k += 1
            if k > #P then vise.log(string.format("vc2vi gt: done, %d points, %d bad", #P, bad)) end
        end
        last = z
    end
end)
L
} > "$V/scripts/vc2vi_gt.luau"
