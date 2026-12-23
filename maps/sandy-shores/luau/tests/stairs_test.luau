-- Walks on native collision all over the map: rest height at far apart points, then a flight of stairs on foot.
local P = { {4371,3944,20}, {4238,3822,20}, {1974+0,6187,60}, {2153,6481,60}, {2925,5770,780}, {4900,4200,60}, {3747,3818,60} }
local t, i = 0, 0
local function say(s, ...) vise.log("far_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t < 2400 or i > #P then return end
    if (t - 2400) % 420 ~= 0 then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if i > 0 then
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        say("point %d: %.1f %.1f %.2f, above ground %.2f, collision %s", i, x or 0, y or 0, z or 0, call("ENTITY::GET_ENTITY_HEIGHT_ABOVE_GROUND", "h->f32", me) or -1, tostring(call("ENTITY::HAS_COLLISION_LOADED_AROUND_ENTITY", "h->b", me)))
    end
    i += 1
    if P[i] then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, P[i][1], P[i][2], P[i][3], false, false, false, 0.0) end
end)
