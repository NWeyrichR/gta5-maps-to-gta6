-- driver_test: takes the driver out of the nearest car and logs the height for 12 s: do they stay on the road near sea level?
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local t, ped, t0, out = 0, nil, 0, {}
vise.on_tick(function()
    t += 1
    if t0 == -1 then return end
    if not ped then
        if t % 60 ~= 30 then return end
        local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        local ok, v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", x, y, z, 60.0, "0x0", 70)
        if not ok or type(v) ~= "string" then return end
        local _, vx, vy, vz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", v, true)
        local b = buffer.create(16)
        local ok2, f = call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", vx, vy, vz, 3.0, true, true, b, false, false, false, false)
        if not ok2 or f ~= true then return end
        local p = buffer.readstring(b, 0, 16)
        local _, e = call("PED::IS_PED_IN_VEHICLE", "h,h,b->b", p, v, false)
        if e ~= true then return end
        ped, t0 = p, t
        call("TASK::TASK_LEAVE_VEHICLE", "h,h,i32->", p, v, 0)
        return
    end
    if (t - t0) % 60 == 0 then
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", ped, true)
        local _, sw = call("PED::IS_PED_SWIMMING", "h->b", ped)
        table.insert(out, string.format("%.0f %.0f %.1f%s", x or 0, y or 0, z or 0, sw == true and " swims" or ""))
        if t - t0 >= 720 then vise.log("vc2vi driver: " .. table.concat(out, "; ")); t0 = -1 end
    end
end)
