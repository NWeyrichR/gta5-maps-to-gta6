-- car_list: every vehicle within about 230 m of the player at any height: place, speed, population type, driver, mission entity, model. Waits 5 s first
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("list: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local t0
vise.on_tick(function()
    local now = call("MISC::GET_GAME_TIMER", "->i32")
    t0 = t0 or now
    if t0 == 0 or now - t0 < 5000 then return end
    t0 = 0
    local X, Y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", call("PLAYER::PLAYER_PED_ID", "->h"), true)
    local seen, n = {}, 0
    for a = -6, 6 do for b = -6, 6 do for _, z in ipairs({ -40, -10, 5, 20, 35, 60 }) do for _, flag in ipairs({ 70, 127 }) do
        local h = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X + a * 36, Y + b * 36, z, 22.0, "0x0", flag)
        if type(h) == "string" and not seen[h] and call("ENTITY::DOES_ENTITY_EXIST", "h->b", h) == true then
            seen[h] = true n += 1
            local x, y, cz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", h, true)
            vise.log(string.format("list: %.0f %.0f %.1f v%.1f type %s driver %s mission %s model %s", x, y, cz, call("ENTITY::GET_ENTITY_SPEED", "h->f32", h) or -1, tostring(call("ENTITY::GET_ENTITY_POPULATION_TYPE", "h->i32", h)),
                tostring(call("VEHICLE::IS_VEHICLE_SEAT_FREE", "h,i32->b", h, -1) == false), tostring(call("ENTITY::IS_ENTITY_A_MISSION_ENTITY", "h->b", h)), tostring(call("ENTITY::GET_ENTITY_MODEL", "h->u64", h))))
        end
    end end end end
    vise.log("list: end " .. n)
end)
