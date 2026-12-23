-- Kills the player once, then says what happens
local t = 0
local function say(s, ...) vise.log("death_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t > 1500 then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 30 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 4300.0, 3850.0, 6.0, false, false, false, 0.0) end
    if t >= 240 and t < 260 then
        call("ENTITY::SET_ENTITY_INVINCIBLE", "h,b,b->", me, false, false)
        call("ENTITY::SET_ENTITY_HEALTH", "h,i32,h,u32->", me, 0, string.rep("\0", 16), 0)
    end
    if t % 60 == 0 then
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, false)
        local cx, cy, cz = call("CAMERA::GET_FINAL_RENDERED_CAM_COORD", "->v3")
        say("t %d dead %s health %s at %.0f %.0f %.0f, camera %.0f %.0f %.0f game camera %s", t, tostring(call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true)), tostring(call("ENTITY::GET_ENTITY_HEALTH", "h->i32", me)), x, y, z, cx, cy, cz, tostring(call("CAMERA::IS_GAMEPLAY_CAM_RENDERING", "->b")))
    end
end)
-- 2
