-- The person nearest to a point: in a car or not, the car's state, and every task of the game that is running in them.
local X, Y, Z = 4187.0, 3708.0, 4.5
local t = 0
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then return "ERR " .. tostring(r[2]):sub(1, 70) end return table.unpack(r, 2, r.n) end
local function say(s) vise.log("who_there: " .. s) end
vise.on_tick(function()
    t += 1
    if t % 180 ~= 0 or t > 800 then return end
    for _, f in ipairs({ { true, true, false, false, false, false }, { false, true, false, false, true, true }, { true, true, true, true, true, true } }) do
        local out = buffer.create(16)
        local ok = call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", X, Y, Z, 12.0, f[1], f[2], out, f[3], f[4], f[5], f[6])
        if ok == true then
            local p = buffer.readstring(out, 0, 16)
            local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", p, true)
            local tasks = {}
            for k = 0, 900 do if call("TASK::GET_IS_TASK_ACTIVE", "h,i32->b", p, k) == true then tasks[#tasks + 1] = tostring(k) end end
            local v = call("PED::GET_VEHICLE_PED_IS_USING", "h,b->h", p, false)
            local more = "on foot"
            if type(v) == "string" and call("ENTITY::DOES_ENTITY_EXIST", "h->b", v) == true then
                more = string.format("car %s v %s engine %s waits %s frozen %s mission %s", tostring(call("ENTITY::GET_ENTITY_MODEL", "h->u64", v)), tostring(call("ENTITY::GET_ENTITY_SPEED", "h->f32", v)), tostring(call("VEHICLE::GET_IS_VEHICLE_ENGINE_RUNNING", "h->b", v)), tostring(call("ENTITY::IS_ENTITY_WAITING_FOR_WORLD_COLLISION", "h->b", v)), tostring(call("ENTITY::_IS_ENTITY_FROZEN", "h->b", v)), tostring(call("TASK::GET_ACTIVE_VEHICLE_MISSION_TYPE", "h->i32", v)))
            end
            say(string.format("%s %.1f %.1f %.2f %s tasks %s", tostring(call("ENTITY::GET_ENTITY_MODEL", "h->u64", p)), x, y, z, more, table.concat(tasks, " ")))
            return
        end
    end
    say("nobody")
end)
