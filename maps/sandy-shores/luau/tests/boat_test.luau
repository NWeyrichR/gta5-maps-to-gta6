-- boat_test: makes a boat on the lake, puts the player at the helm, drives it for 15 s and logs height, speed and distance. Copy to scripts/ with the game running.
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local MODEL, X, Y = vise.mm3_64("dinghy"), 3300.0, 4150.0
local t, step, boat, x0, y0, lo, hi, t0 = 0, "go", nil, 0, 0, 99, -99, 0
local function say(...) vise.log("vc2vi boat: " .. string.format(...)) end
vise.on_tick(function()
    t += 1
    if step == "end" then return end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if step == "go" then
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, false)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X - 6, Y, 1.0, false, false, false, 0.0)
        call("STREAMING::REQUEST_MODEL", "u64->", MODEL)
        step, t0 = "load", t
    elseif step == "load" then
        local _, ok = call("STREAMING::HAS_MODEL_LOADED", "u64->b", MODEL)
        if ok == true and t - t0 > 120 then
            call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", MODEL, X, Y, 0.5, 1.5)
            step, t0 = "find", t
        elseif t - t0 > 1200 then say("model did not load") step = "end" end
    elseif step == "find" then
        local ok, v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X, Y, 0.0, 25.0, "0x0", 12294)
        local _, e = call("ENTITY::DOES_ENTITY_EXIST", "h->b", v)
        if ok and type(v) == "string" and e == true then
            boat = v
            call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", v, true, true)
            call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", me, v, -1)
            call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", v, true, true, false)
            step, t0 = "float", t
        elseif t - t0 > 600 then say("boat not found") step = "end" end
    else
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", boat, true)
        if not z then return end
        lo, hi = math.min(lo, z), math.max(hi, z)
        if step == "float" and t - t0 > 400 then
            local _, s = call("PED::IS_PED_IN_VEHICLE", "h,h,b->b", me, boat, false)
            say("floats at %.2f..%.2f, player aboard %s", lo, hi, tostring(s))
            step, t0, x0, y0, lo, hi = "drive", t, x, y, 99, -99
        elseif step == "drive" then
            local _, h = call("ENTITY::GET_ENTITY_HEADING", "h->f32", boat)
            local _, _, _, vz = call("ENTITY::GET_ENTITY_VELOCITY", "h,i32->v3", boat, -1)
            call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", boat, -math.sin(h) * 14, math.cos(h) * 14, vz or 0)
            if t - t0 > 900 then
                say("drove %.0f m, height %.2f..%.2f, now at %.0f %.0f", math.sqrt((x - x0) ^ 2 + (y - y0) ^ 2), lo, hi, x, y)
                step = "end"
            end
        end
    end
end)
