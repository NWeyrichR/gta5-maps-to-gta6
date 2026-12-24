-- cars_twice: 700 m away, back to the edge of the city, count the game's own empty cars under our ground; one switch after the other. "away:" lines
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("away: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local X, Y = 1768.0, -250.5
local OURS = {} for _, n in ipairs({ "rancher", "emperor", "bobcatxl", "granger", "rebel", "mesa", "sanchez" }) do OURS[string.upper(tostring(vise.mm3_64(n)))] = true end
local step, t0, frames = 0, nil, 0
local function find()
    local seen, out = {}, {}
    for a = -6, 6 do for b = -6, 6 do for _, z in ipairs({ -12, 5 }) do for _, flag in ipairs({ 70, 127 }) do
        local h = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X + a * 36, Y + b * 36, z, 22.0, "0x0", flag)
        if type(h) == "string" and not seen[h] and call("ENTITY::DOES_ENTITY_EXIST", "h->b", h) == true then
            seen[h] = true
            local _, _, cz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", h, true)
            local model = string.upper(tostring(call("ENTITY::GET_ENTITY_MODEL", "h->u64", h)))
            if (cz or 99) < 14 and call("VEHICLE::IS_VEHICLE_SEAT_FREE", "h,i32->b", h, -1) == true then table.insert(out, h) end
        end
    end end end end
    return out
end
local function go(x, y, z) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", call("PLAYER::PLAYER_PED_ID", "->h"), x, y, z, false, false, false, 0.0) end
local A = { -800.0, -3000.0, -200.0, 5500.0, 7800.0, 300.0 }
local tests = {
    { "nothing switched", function() end },
    { "second visit", function() end },
}
local i, back = 1, false
vise.on_tick(function()
    if i > #tests then return end
    local now = call("MISC::GET_GAME_TIMER", "->i32")
    frames += 1
    tests[i][2]()
    if not t0 then t0 = now go(2300, -950, 40.0) return end
    if not back and now - t0 > 7000 then back = true t0 = now go(X, Y, 35.0)
    elseif back and now - t0 > 11000 then
        vise.log("away: " .. tests[i][1] .. ": " .. #find() .. " cars")
        i += 1 back = false t0 = now
        if i > #tests then vise.log("away: end") else go(2300, -950, 40.0) end
    end
end)
