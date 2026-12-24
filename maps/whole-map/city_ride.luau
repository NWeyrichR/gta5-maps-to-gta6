-- city_ride: the player is moved along GTA V's streets like a car (12 m/s) in a loop, with the player's own camera; "drive: photo n" every 12 s
local PATH = {
--PATH--
}
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("drive: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local s, last, shot, n, i, done = 0, nil, 0, 0, 1, false
vise.on_tick(function()
    if done then return end
    local now = call("MISC::GET_GAME_TIMER", "->i32")
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if not last then last, shot = now, now + 6000 call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 12, 0, 0, true) call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true) end
    if now < shot - 0 and n == 0 and s == 0 then local p = PATH[1] call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, p[1], p[2], p[3] + 1.0, false, false, false, 0.0) last = now if now < shot - 500 then return end end
    s += math.min(now - last, 100) / 1000 * 12
    last = now
    while i < #PATH do
        local a, b = PATH[i], PATH[i + 1]
        local d = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
        if s <= d then
            local f = s / d
            call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f + 1.0, false, false, false, 0.0)
            call("ENTITY::SET_ENTITY_HEADING", "h,f32->", me, math.atan2(-(b[1] - a[1]), b[2] - a[2]))
            break
        end
        s -= d
        i += 1
    end
    if now - shot > 12000 or i >= #PATH then
        shot = now n += 1
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        vise.log(string.format("drive: photo %d at %.0f %.0f %.1f", n, x, y, z))
        if i >= #PATH or n >= 18 then done = true call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, false) vise.log("drive: end") end
    end
end)
