-- Stands the player in front of a ladder, asks for the game's own climb and writes down whether they go up.
local X, Y, Z, NX, NY = 4361.61, 3901.65, 1.1, 0.866, 0.5
local t = 0
local function say(s, ...) vise.log("ladder_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t < 3000 or t > 4300 then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 3000 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X + NX * 0.8, Y + NY * 0.8, Z + 1.1, false, false, false, 0.0) call("ENTITY::SET_ENTITY_HEADING", "h,f32->", me, 120.0) end
    if t == 3400 then say("climb") call("TASK::TASK_CLIMB_LADDER", "h,b->", me, true) end
    if t % 60 == 0 then
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        say("t %d at %.2f %.2f %.2f climbing %s", t, x or 0, y or 0, z or 0, tostring(call("PED::_IS_PED_CLIMBING_LADDER", "h->b", me)))
    end
end)
