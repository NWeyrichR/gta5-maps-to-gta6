-- death_test: holds the player 72 s of game time at each point; the game kills people who are too far out at sea
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local P = { {4900, 5300}, {3900, 6600}, {3400, 7500}, {4900, 5900}, {4400, 6600}, {3900, 7300}, {4400, 5900}, {5000, 4600} }
local k, t0, last, rest = 1, nil, 0, 0
vise.on_tick(function()
    if k > #P then return end
    local _, now = call("MISC::GET_GAME_TIMER", "->i32")
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if now < rest then return end
    local p = P[k]
    if not t0 then
        t0 = now
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, p[1], p[2], 60.0, false, false, false, 0.0)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true)
    end
    if now - last < 1000 then return end
    last = now
    local _, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    local _, dead = call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true)
    local _, hp = call("ENTITY::GET_ENTITY_HEALTH", "h->i32", me)
    local gone = not x or (x - p[1]) ^ 2 + (y - p[2]) ^ 2 > 2500
    if dead == true or gone or now - t0 > 72000 then
        vise.log(string.format("vc2vi death: %d %d: %s after %.0f s, health %s", p[1], p[2], dead == true and "DEAD" or gone and "MOVED AWAY" or "alive", (now - t0) / 1000, tostring(hp)))
        k += 1; t0 = nil
        if dead == true or gone then rest = now + 25000 end -- wait for the respawn
    end
end)
