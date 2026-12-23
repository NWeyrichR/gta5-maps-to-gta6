-- Does the game itself drive and walk on the ported map? Three cars get the game's own "drive around" and three people "wander"; nothing holds them.
-- Then a shot is fired: do they run?
local t, busy, cars, people = 0, nil, {}, {}
local CARS = { "rancher", "emperor", "bobcatxl" }
local MAN = vise.mm3_64("a_m_m_myways_00")
local function say(s, ...) vise.log("native_ai: " .. string.format(s, ...)) end
local bad = {}
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then if not bad[f] then bad[f] = true say("%s: %s", f, tostring(r[2])) end return nil end return table.unpack(r, 2, r.n) end
local AT = { { 4300.0, 3850.0 }, { 4371.0, 3944.0 }, { 4231.0, 3855.0 } }
local function near_ped(x, y, z, r)
    local out = buffer.create(16)
    if call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", x, y, z, r, true, true, out, false, false, false, false) == true then return buffer.readstring(out, 0, 16) end
end
local step, i, at = "car", 1, 0
vise.on_tick(function()
    t += 1
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 1 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 4310.0, 3880.0, 6.0, false, false, false, 0.0) end
    if t < 300 then return end
    if i <= 3 then
        local model = vise.mm3_64(CARS[i])
        local px, py = AT[i][1], AT[i][2]
        if step == "car" then
            if call("STREAMING::HAS_MODEL_LOADED", "u64->b", model) ~= true or call("STREAMING::HAS_MODEL_LOADED", "u64->b", MAN) ~= true then
                call("STREAMING::REQUEST_MODEL", "u64->", model) call("STREAMING::REQUEST_MODEL", "u64->", MAN) return
            end
            call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", model, px, py, 4.5, 0.5) step, at = "car2", t
        elseif step == "car2" and t - at > 60 then
            local v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", px, py, 3.0, 12.0, model, 70)
            if v and call("ENTITY::DOES_ENTITY_EXIST", "h->b", v) == true then
                cars[i] = { v = v } call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", v, true, true)
                call("VISE::_CREATE_PED", "u64,v3,f32->i32", MAN, px + 4.0, py, 4.5, 0.0) step, at = "man", t
            elseif t - at > 400 then say("car %d not found", i) i, step = i + 1, "car" end
        elseif step == "man" and t - at > 60 then
            local p = near_ped(px + 4, py, 4, 5.0)
            if p and p ~= me then
                call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", p, true, true)
                call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", p, cars[i].v, -1)
                cars[i].p, step, at = p, "go", t
            elseif t - at > 400 then say("driver %d not found", i) i, step = i + 1, "car" end
        elseif step == "go" and t - at > 60 then
            call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", cars[i].v, true, true, false)
            call("TASK::TASK_VEHICLE_DRIVE_WANDER", "h,h,f32,i32,i32->", cars[i].p, cars[i].v, 14.0, 786603, 0)
            say("car %d told to drive", i) call("VISE::_CREATE_PED", "u64,v3,f32->i32", MAN, 4310.0 + 5 * i, 3890.0, 4.5, 0.0) step, at = "walker", t
        elseif step == "walker" and t - at > 60 then
            local p = near_ped(4310 + 5 * i, 3890, 3.5, 2.4)
            if p and p ~= me then
                call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", p, true, true)
                call("TASK::TASK_WANDER_STANDARD", "h,f32,i32->", p, 40000.0, 0) people[#people + 1] = p
            else say("walker %d not found", i) end
            i, step = i + 1, "car"
        end
        return
    end
    if t % 60 == 0 and t < 4000 then
        local s = {}
        for k, c in pairs(cars) do if c.p then
            local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", c.v, true)
            s[#s + 1] = string.format("car%d %.0f %.0f %.1f v%.1f", k, x or 0, y or 0, z or 0, call("ENTITY::GET_ENTITY_SPEED", "h->f32", c.v) or -1)
        end end
        for k, p in ipairs(people) do
            local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", p, true)
            s[#s + 1] = string.format("man%d %.0f %.0f up %.2f v%.1f flee %s", k, x or 0, y or 0, call("ENTITY::GET_ENTITY_HEIGHT_ABOVE_GROUND", "h->f32", p) or -1, call("ENTITY::GET_ENTITY_SPEED", "h->f32", p) or -1, tostring(call("PED::IS_PED_FLEEING", "h->b", p)))
        end
        for a = 1, #s, 3 do say("%d %s", t, table.concat(s, ", ", a, math.min(a + 2, #s))) end
    end
end)
