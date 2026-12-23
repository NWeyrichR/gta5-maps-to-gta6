-- border_test: stands beyond the kill border; every 40 s the player is inside for one frame. Alive after 150 s = the game's timer starts again.
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local OUT, IN = {4900.0, 6600.0, 60.0}, {2300.0, 6600.0, 60.0}
local t0, last, back = nil, 0, nil
local done = false
local function put(me, p) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, p[1], p[2], p[3], false, false, false, 0.0) end
vise.on_tick(function()
    if done then return end
    local _, now = call("MISC::GET_GAME_TIMER", "->i32")
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if not t0 then
        t0, last = now, now
        put(me, OUT); call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true)
        vise.log("vc2vi border: start")
    end
    if back then put(me, OUT); back = nil
    elseif now - last > 40000 then last = now; put(me, IN); back = true; vise.log("vc2vi border: blink") end
    local _, dead = call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true)
    if dead == true or now - t0 > 150000 then
        vise.log(string.format("vc2vi border: %s after %.0f s", dead == true and "DEAD" or "alive", (now - t0) / 1000)); done = true
    end
end)
