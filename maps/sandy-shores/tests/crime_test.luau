-- A real crime in front of the police station: an explosion of the player's among the officers. What comes of it, once a second.
local t = 0
local function say(s, ...) vise.log("crime_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t > 5400 then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 60 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 4262.0, 3806.0, 4.0, false, false, false, 0.0) end
    if t == 900 then call("FIRE::ADD_OWNED_EXPLOSION", "h,v3,i32,f32,b,b,f32->", me, 4256.8, 3824.2, 3.4, 0, 1.0, true, false, 1.0) say("explosion") end
    if t < 880 or t % 120 ~= 1 then return end
    local id = call("PLAYER::PLAYER_ID", "->h")
    say("t %d level %s pursuers %s incident %s jurisdiction of player %s", t, tostring(call("PLAYER::GET_PLAYER_WANTED_LEVEL", "h->i32", id)), tostring(call("LAW::_GET_NUM_LAW_PURSUERS", "h->i32", me)),
        tostring(call("LAW::_HAS_LAW_WANTED_INCIDENT_FOR_PED", "h->b", me)), tostring(call("LAW::_GET_JURISDICTION_OF_PED", "h->u32", me)))
end)
