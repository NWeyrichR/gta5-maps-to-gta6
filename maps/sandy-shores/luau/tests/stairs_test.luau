-- stairs_test: puts the player at the foot of a diagonal flight of stairs, looking up it, and logs the way while W is held (game.ps1 hold 87,17,6000).
local t = 0
local function say(s, ...) vise.log("stairs_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 1 then
        call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 12, 0, 0, true)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 4171.4, 4065.7, 5.0, false, false, false, 0.0)
    elseif t == 400 then
        call("ENTITY::SET_ENTITY_HEADING", "h,f32->", me, 200.7) say("asked 200.7, is %s", tostring(call("ENTITY::GET_ENTITY_HEADING", "h->f32", me)))
    elseif t == 440 then
        say("40 ticks later %s", tostring(call("ENTITY::GET_ENTITY_HEADING", "h->f32", me)))
        call("ENTITY::SET_ENTITY_HEADING", "h,f32->", me, math.rad(200.7)) say("asked %.2f, is %s", math.rad(200.7), tostring(call("ENTITY::GET_ENTITY_HEADING", "h->f32", me)))
    elseif t == 500 then
        say("60 ticks later %s", tostring(call("ENTITY::GET_ENTITY_HEADING", "h->f32", me)))
        call("CAMERA::_RESET_GAMEPLAY_CAM_HEADING_AND_PITCH", "->")
    elseif t == 560 then say("ready")
    elseif t == 1700 then say("end") end
    if t >= 560 and t < 1700 and t % 25 == 0 then
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, false)
        say("t %d at %.2f %.2f %.2f speed %.2f stairs flag %s", t, x or 0, y or 0, z or 0, call("ENTITY::GET_ENTITY_SPEED", "h->f32", me) or -1, tostring(call("PED::GET_PED_CONFIG_FLAG", "h,i32,b->b", me, 253, true)))
    end
end)
