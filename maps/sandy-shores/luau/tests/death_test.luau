-- death_test: kills the player once at Sandy Shores and says every 10 ticks what happens: dead or not, place, camera, speed of time, fades.
local t = 0
local X, Y, Z = 3747.0, 3818.0, 4.5
local function say(s, ...) vise.log("death_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local was
vise.on_tick(function()
    t += 1
    if t > 1500 then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 10 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X, Y, Z, false, false, false, 0.0) call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 12, 0, 0, true) end
    if t >= 500 and t < 520 and call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true) ~= true then
        call("ENTITY::SET_ENTITY_INVINCIBLE", "h,b,b->", me, false, false)
        call("ENTITY::SET_ENTITY_HEALTH", "h,i32,h,u32->", me, 0, string.rep("\0", 16), 0)
    end
    if t == 200 then say("ready before") elseif t == 515 then say("ready down") elseif t == 900 then say("ready after") elseif t == 1490 then call("ENTITY::SET_ENTITY_INVINCIBLE", "h,b,b->", me, true, false) say("end") end
    if t >= 490 and t < 900 and t % 10 == 0 then
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, false)
        local cx, cy, cz = call("CAMERA::GET_FINAL_RENDERED_CAM_COORD", "->v3")
        say("t %d ms %s dead %s health %s at %.1f %.1f %.1f heading %.0f camera %.1f %.1f %.1f gamecam %s faded %s", t, tostring(call("MISC::GET_GAME_TIMER", "->i32")), tostring(call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true)), tostring(call("ENTITY::GET_ENTITY_HEALTH", "h->i32", me)), x, y, z, call("ENTITY::GET_ENTITY_HEADING", "h->f32", me) or -1, cx, cy, cz,
            tostring(call("CAMERA::IS_GAMEPLAY_CAM_RENDERING", "->b")), tostring(call("CAMERA::IS_SCREEN_FADED_OUT", "->b")))
    end
end)
