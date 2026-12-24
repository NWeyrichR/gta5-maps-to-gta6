-- car_drop: drops the car, player inside, from 40 m in the town: normal damage has to stay. Writes down the car's state every 2.5 s.
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("drop: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local AT, MODEL = { 4306.0, 3905.0, 45.0 }, vise.mm3_64("rancher")
local t0, car, last, step, tick = nil, nil, 0, 0, 0
vise.on_tick(function()
    tick += 1
    if step == 9 or tick < 60 then return end
    local me, now = call("PLAYER::PLAYER_PED_ID", "->h"), call("MISC::GET_GAME_TIMER", "->i32")
    if step == 0 then
        call("STREAMING::REQUEST_MODEL", "u64->", MODEL)
        if call("STREAMING::HAS_MODEL_LOADED", "u64->b", MODEL) == true then
            call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 4300.0, 3905.0, 5.0, false, false, false, 0.0)
            call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", MODEL, 4306.0, 3905.0, 5.0, 0.0)
            step, last = 1, now
        end
    elseif step == 1 and now - last > 3000 then
        car = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", 4306.0, 3905.0, 5.0, 15.0, MODEL, 70)
        call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", car, true, true)
        call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", me, car, -1)
        call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", car, true, true, false)
        step, last = 2, now
    elseif step == 2 and now - last > 3000 then
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", car, AT[1], AT[2], AT[3], false, false, false, 0.0)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", car, false)
        step, t0, last = 3, now, 0
        vise.log("drop: there")
    elseif step == 3 and now - last > 2500 then
        last = now
        vise.log(string.format("drop: %3.0f s engine %s tank %s body %s running %s driveable %s in car %s me %s dead %s", (now - t0) / 1000,
            tostring(call("VEHICLE::GET_VEHICLE_ENGINE_HEALTH", "h->f32", car)), tostring(call("VEHICLE::GET_VEHICLE_PETROL_TANK_HEALTH", "h->f32", car)), tostring(call("VEHICLE::GET_VEHICLE_BODY_HEALTH", "h->f32", car)),
            tostring(call("VEHICLE::GET_IS_VEHICLE_ENGINE_RUNNING", "h->b", car)), tostring(call("VEHICLE::IS_VEHICLE_DRIVEABLE", "h,b,b->b", car, false, false)), tostring(call("PED::IS_PED_IN_VEHICLE", "h,h,b->b", me, car, false)),
            tostring(call("ENTITY::GET_ENTITY_HEALTH", "h->i32", me)), tostring(call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true))))
        if now - t0 > 15000 then
            step = 9
            call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", car, false)
            call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 2056.0, 6426.0, 32.0, false, false, false, 0.0)
            vise.log("drop: end")
        end
    end
end)
