-- walk_test: walkers near sea level sink to height 0.9. One walker per idea; logs their height above the ground.
local P = {{4284.6,3893.7,1.73},{4288.1,3895.7,1.67},{4291.6,3897.7,1.62},{4295.0,3899.7,1.57},{4298.5,3901.7,1.52},{4302.0,3903.7,1.49},{4305.4,3905.7,1.45},{4308.9,3907.7,1.42},{4312.4,3909.7,1.39},{4315.8,3911.8,1.37},{4319.3,3913.8,1.34},{4322.7,3915.7,1.33},{4326.2,3917.7,1.32},{4329.7,3919.7,1.32},{4333.1,3921.8,1.31},{4336.6,3923.8,1.31},{4340.0,3925.8,1.31},{4343.5,3927.8,1.31},{4347.0,3929.8,1.31},{4350.4,3931.8,1.31},{4353.9,3933.8,1.31},{4357.4,3935.8,1.31},{4360.8,3937.8,1.31},{4364.3,3939.8,1.31},{4367.7,3941.8,1.31},{4371.2,3943.8,1.30},{4374.7,3945.7,1.30},{4378.2,3947.7,1.29},{4381.7,3949.7,1.29},{4385.1,3951.7,1.28},{4388.6,3953.6,1.28},{4392.1,3955.6,1.28},{4395.6,3957.6,1.28},{4399.0,3959.6,1.28},{4402.5,3961.6,1.28},{4405.9,3963.6,1.28}}
local WALK = "0x" .. "FFFFFFFF" .. "3F800000"
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local M = vise.mm3_64("s_m_x_aa_farmworkerrural_00")
local W = {}
local N = { "control", "ped gravity off", "entity gravity off", "height set every tick", "collision off", "velocity up", "both gravity off + z", "wait for collision" }
local t, i, find = 0, 1, false
local function at(k) return P[math.clamp(k, 1, #P)] end
local function idea(w, first)
    local h = w.h
    if w.i == 2 and first then call("PED::SET_PED_GRAVITY", "h,b->", h, false) end
    if (w.i == 3 or w.i == 7) and first then call("ENTITY::SET_ENTITY_HAS_GRAVITY", "h,b->", h, false) end
    if w.i == 7 and first then call("PED::SET_PED_GRAVITY", "h,b->", h, false) end
    if w.i == 5 and first then call("ENTITY::SET_ENTITY_COLLISION", "h,b,b->", h, false, false) end
    if w.i == 8 and first then call("ENTITY::_SET_WAIT_FOR_COLLISIONS_BEFORE_PROBE", "h,b->", h, true) end
end
local function gz(x, y)
    local b, bd = P[1], 1e9
    for _, p in ipairs(P) do local d = (p[1] - x) ^ 2 + (p[2] - y) ^ 2 if d < bd then b, bd = p, d end end
    return b[3]
end
vise.on_tick(function()
    t += 1
    if t == 1 then call("STREAMING::REQUEST_MODEL", "u64->", M) end
    if t < 200 then return end
    if i <= #N then
        local p = at(i * 3)
        if not find then
            call("VISE::_CREATE_PED", "u64,v3,f32->i32", M, p[1], p[2], p[3] + 1.0, 0.0)
            find = t
        elseif t - find > 5 then
            local out = buffer.create(16)
            local ok, f = call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", p[1], p[2], p[3] + 1.0, 3.0, true, true, out, false, false, false, false)
            if ok and f == true then
                local w = { h = buffer.readstring(out, 0, 16), i = i, k = i * 3, log = {} }
                call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", w.h, true, true)
                call("PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS", "h,b->", w.h, true)
                call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", w.h, p[1], p[2], p[3] + 1.0, false, false, false, 0.0)
                call("ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG", "h,b,b->", w.h, true, true)
                idea(w, true)
                table.insert(W, w); i += 1; find = false
            elseif t - find > 300 then vise.log("vc2vi walk: no ped " .. i); i += 1; find = false end
        end
        return
    end
    if not W.t0 then W.t0 = t end
    local e = t - W.t0
    for _, w in ipairs(W) do
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", w.h, true)
        if z then
            local g = gz(x, y)
            if e % 60 == 0 and e <= 900 then table.insert(w.log, string.format("%.1f", z - g)) end
            if e % 90 == 1 and e < 900 then
                w.k += 3
                local q = at(w.k + 4)
                call("TASK::TASK_GO_STRAIGHT_TO_COORD", "h,v3,u64,u64,u64,u64,u64,u64,u64,u64->", w.h, q[1], q[2], q[3] + 1.0, WALK, "0x0", "0x0", "0x0", "0x0", "0x0", "0x0", "0x0")
            end
            if (w.i == 4) and z < g + 0.95 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", w.h, x, y, g + 1.0, true, false, false, 0.0) end
            if w.i == 6 and z < g + 0.95 then call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", w.h, 0, 0, 1.0) end
            if e == 900 then
                local _, wet = call("ENTITY::IS_ENTITY_IN_WATER", "h->b", w.h)
                local _, sw = call("PED::IS_PED_SWIMMING", "h->b", w.h)
                vise.log(string.format("vc2vi walk: %s: moved to %.0f %.0f, wet %s swim %s: %s", N[w.i], x, y, tostring(wet), tostring(sw), table.concat(w.log, " ")))
                call("PED::DELETE_PED", "buf->", buffer.fromstring(w.h))
            end
        end
    end
    if e == 901 then vise.log("vc2vi walk: done") end
end)
