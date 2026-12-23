-- drops the player at 30 points over the whole map: does the ground hold everywhere?
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local P = {}
for y = 3450, 5250, 450 do for x = 2100, 4900, 560 do P[#P + 1] = {x, y} end end
local k, t, last = 1, 0, 0
vise.on_tick(function()
    if k > #P then return end
    t += 1
    local p = P[k]
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 1 or t == 100 then
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, p[1], p[2], 200.0, false, false, false, 0.0)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, t == 1)
    elseif t > 130 and t % 20 == 0 then
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        local _, wet = call("ENTITY::IS_ENTITY_IN_WATER", "h->b", me)
        if z < -12 or wet or math.abs(z - last) < 0.03 or t > 700 then
            vise.log(string.format("vc2vi ground: %d %s at %.0f %.0f %.2f (from %d %d)", k, wet and "water" or z < -12 and "FELL" or t > 700 and "MOVING" or "stands", x, y, z, p[1], p[2]))
            t = 0; k += 1
            if k > #P then vise.log("vc2vi ground: done") end
        end
        last = z
    end
end)
