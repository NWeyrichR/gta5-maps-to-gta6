-- city_drive: the game itself drives the player through the city for three minutes; "drive: photo n" every 10 s, with place, speed and the cars nearby. The camera is the player's.
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("drive: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local X, Y, Z, MODEL = 1384.0, -1119.0, 6.0, vise.mm3_64("buffalo")
local step, last, car, n, tick, still = 0, 0, nil, 0, 0, 0
vise.on_tick(function()
    tick += 1
    if step == 9 or tick < 60 or tick % 10 ~= 0 then return end
    local me, now = call("PLAYER::PLAYER_PED_ID", "->h"), call("MISC::GET_GAME_TIMER", "->i32")
    if step == 0 then
        call("STREAMING::REQUEST_MODEL", "u64->", MODEL)
        if call("STREAMING::HAS_MODEL_LOADED", "u64->b", MODEL) ~= true then return end
        call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 12, 0, 0, true)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X + 3, Y, Z + 0.5, false, false, false, 0.0)
        step, last = 1, now
    elseif step == 1 and now - last > 6000 then
        call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", MODEL, X, Y, Z, 2.10)
        step, last = 2, now
    elseif step == 2 and now - last > 2500 then
        car = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X, Y, Z, 12.0, MODEL, 70)
        if type(car) ~= "string" or call("ENTITY::DOES_ENTITY_EXIST", "h->b", car) ~= true then vise.log("drive: no car") step = 9 vise.log("drive: end") return end
        call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", car, true, true)
        call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", me, car, -1)
        call("PLAYER::SET_EVERYONE_IGNORE_PLAYER", "h,b->", call("PLAYER::PLAYER_ID", "->h"), true)
        call("VEHICLE::SET_VEHICLE_DOORS_LOCKED", "h,i32->", car, 4)
        call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", car, true, true, false)
        call("TASK::TASK_VEHICLE_DRIVE_WANDER", "h,h,f32,i32,i32->", me, car, 13.0, 786603, 0)
        step, last = 3, now
    elseif step == 3 and now - last > 10000 then
        last = now n += 1
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        local v = call("ENTITY::GET_ENTITY_SPEED", "h->f32", car) or -1
        local seen, cars, moving = {}, 0, 0
        for a = -5, 5 do for b = -5, 5 do
            local h = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", x + a * 36, y + b * 36, z, 27.0, "0x0", 70)
            if type(h) == "string" and not seen[h] and h ~= car and call("ENTITY::DOES_ENTITY_EXIST", "h->b", h) == true then
                seen[h] = true cars += 1
                if (call("ENTITY::GET_ENTITY_SPEED", "h->f32", h) or 0) > 1 then moving += 1 end
            end
        end end
        vise.log(string.format("drive: photo %d at %.0f %.0f %.1f, %.1f m/s, cars near %d, moving %d, collision %s", n, x, y, z, v, cars, moving, tostring(call("ENTITY::HAS_COLLISION_LOADED_AROUND_ENTITY", "h->b", car))))
        if v < 0.5 then still += 1 end
        if n >= 18 then step = 9 vise.log("drive: end, stood still at " .. still .. " of " .. n) end
    end
end)
