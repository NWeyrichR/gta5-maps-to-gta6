-- crash_car: a car runs once at 13 m/s into the pole at 2427 -591, rests 8 s, then is pushed at 4 m/s against it once a second for 12 s. "crash:" lines: speed, engine, body and tank health, every second
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("crash: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local X, Y, Z, H, MODEL = 2434.0, -604.0, 31.9, 0.497, vise.mm3_64("buffalo")
local step, t0, car, said = 0, 0, nil, 0
vise.on_tick(function()
    local me, now = call("PLAYER::PLAYER_PED_ID", "->h"), call("MISC::GET_GAME_TIMER", "->i32")
    if step == 0 then
        call("STREAMING::REQUEST_MODEL", "u64->", MODEL)
        if call("STREAMING::HAS_MODEL_LOADED", "u64->b", MODEL) ~= true then return end
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X + 4, Y, Z, false, false, false, 0.0)
        step, t0 = 1, now
    elseif step == 1 and now - t0 > 5000 then
        call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", MODEL, X, Y, Z, H)
        step, t0 = 2, now
    elseif step == 2 and now - t0 > 2500 then
        car = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X, Y, Z, 12.0, MODEL, 70)
        if type(car) ~= "string" then vise.log("crash: no car, end") step = 9 return end
        call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", car, true, true)
        call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", me, car, -1)
        call("VEHICLE::SET_VEHICLE_FORWARD_SPEED", "h,f32,b->", car, 13.0, false)
        step, t0, said = 3, now, 0
    elseif step == 3 then
        local t = (now - t0) // 1000
        if t ~= said then
            said = t
            local x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", car, true)
            vise.log(string.format("crash: %d s at %.1f %.1f, %.1f m/s, engine %.3f body %.3f tank %.3f", t, x or 0, y or 0, call("ENTITY::GET_ENTITY_SPEED", "h->f32", car) or -1,
                call("VEHICLE::GET_VEHICLE_ENGINE_HEALTH", "h->f32", car) or -1, call("VEHICLE::GET_VEHICLE_BODY_HEALTH", "h->f32", car) or -1, call("VEHICLE::GET_VEHICLE_PETROL_TANK_HEALTH", "h->f32", car) or -1))
            if t >= 8 and t < 20 then call("VEHICLE::SET_VEHICLE_FORWARD_SPEED", "h,f32,b->", car, 4.0, false) end
            if t >= 24 then step = 9 vise.log("crash: end") end
        end
    end
end)
