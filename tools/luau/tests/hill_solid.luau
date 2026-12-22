local P = { {1600,4500,215}, {1500,5000,240}, {1500,5400,270}, {2000,3300,220}, {2600,3200,250}, {2250,4540,92} }
local i, t0, done = 0, 0, false
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
vise.on_tick(function()
    if done then return end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h"); local _, now = call("MISC::GET_GAME_TIMER", "->i32")
    if i == 0 or now - t0 > 9000 then
        if i > 0 then
            local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
            local _, v = call("ENTITY::GET_ENTITY_SPEED", "h->f32", me)
            vise.log(string.format("HILL %d at %.0f %.0f rests at %.1f speed %s", i, x, y, z, tostring(v)))
        end
        i += 1; t0 = now
        if not P[i] then done = true; return end
        call("ENTITY::SET_ENTITY_COORDS", "h,v3,b,b,b,b->", me, P[i][1], P[i][2], P[i][3], false, false, false, false)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, false)
    end
end)
