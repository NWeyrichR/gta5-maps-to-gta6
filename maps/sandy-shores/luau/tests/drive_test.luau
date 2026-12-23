-- drive_test: a car follows the longest road at SPEED m/s; does the ground hold and does loading keep up?
local SPEED = 45.0
local P = {--ROAD--} -- {x,y,z} every 12 m, from the generated roads
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local MODEL, X, Y, Z = vise.mm3_64("dubsta"), P[1][1], P[1][2], P[1][3]
local t, step, car, t0, k, low, m, lx, ly, fell = 0, "go", nil, 0, 2, 0, 0, nil, nil, 0
local function say(...) vise.log("vc2vi drive: " .. string.format(...)) end
local function ang(k) return math.atan2(-(P[k][1] - P[k - 1][1]), P[k][2] - P[k - 1][2]) end
vise.on_tick(function()
    t += 1
    if step == "end" then return end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if step == "go" then
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X + 4, Y, Z + 1.5, false, false, false, 0.0)
        call("STREAMING::REQUEST_MODEL", "u64->", MODEL)
        step, t0 = "load", t
    elseif step == "load" then
        local _, ok = call("STREAMING::HAS_MODEL_LOADED", "u64->b", MODEL)
        if ok == true and t - t0 > 500 then
            call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", MODEL, X, Y, Z + 0.8, ang(2))
            step, t0 = "find", t
        elseif t - t0 > 1200 then say("model did not load") step = "end" end
    elseif step == "find" then
        local ok, v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X, Y, Z, 15.0, "0x0", 70)
        local _, e = call("ENTITY::DOES_ENTITY_EXIST", "h->b", v)
        if ok and type(v) == "string" and e == true then
            car = v
            call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", v, true, true)
            call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", me, v, -1)
            call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", v, true, true, false)
            step, t0 = "drive", t + 120
        elseif t - t0 > 600 then say("car not found") step = "end" end
    elseif t > t0 then
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", car, true)
        if not z then return end
        if lx then m += math.sqrt((x - lx) ^ 2 + (y - ly) ^ 2) end
        lx, ly = x, y
        while k < #P and (P[k][1] - x) ^ 2 + (P[k][2] - y) ^ 2 < 15 ^ 2 do k += 1 end
        low = math.min(low, z - P[k][3])
        if z < P[k][3] - 15 then fell += 1 end
        local dx, dy = P[k][1] - x, P[k][2] - y
        local d = math.max(0.1, math.sqrt(dx * dx + dy * dy))
        local _, _, _, vz = call("ENTITY::GET_ENTITY_VELOCITY", "h,i32->v3", car, -1)
        call("ENTITY::SET_ENTITY_HEADING", "h,f32->", car, math.atan2(-dx, dy))
        call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", car, dx / d * SPEED, dy / d * SPEED, math.min(vz or 0, 3))
        if k >= #P or t - t0 > 5400 or fell > 60 then
            say("%.0f m in %.0f s, point %d of %d, lowest %.1f m against the road ahead, below the ground %d ticks, now at %.0f %.0f %.1f", m, (t - t0) / 60, k, #P, low, fell, x, y, z)
            step = "end"
        end
    end
end)
