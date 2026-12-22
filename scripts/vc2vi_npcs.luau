-- VC2VI: simple traffic on North Yankton's main road (test version).
-- Cars with a driver keep to the right lane; people walk along both sides. The route is GTA V's own road nodes (tools/gen_npcs.py).
-- Everything is made 110-175 m away from the player and removed past 205 m. F12 turns it on and off.
local ROAD = {
    { 2040.8, 4543.5, 82.8 },
    { 2058.8, 4543.0, 82.8 },
    { 2076.8, 4542.2, 82.8 },
    { 2094.8, 4541.5, 82.8 },
    { 2106.8, 4540.8, 82.8 },
    { 2124.8, 4539.8, 82.8 },
    { 2136.5, 4539.0, 82.8 },
    { 2154.5, 4537.8, 82.8 },
    { 2169.5, 4536.5, 82.8 },
    { 2184.5, 4535.2, 82.8 },
    { 2202.5, 4533.8, 82.8 },
    { 2220.2, 4532.0, 82.8 },
    { 2232.2, 4531.0, 82.8 },
    { 2250.2, 4529.5, 82.8 },
    { 2268.2, 4528.0, 82.8 },
    { 2280.0, 4526.8, 82.8 },
    { 2298.0, 4525.2, 82.8 },
    { 2316.0, 4523.8, 82.8 },
    { 2333.8, 4522.2, 82.8 },
    { 2345.8, 4521.0, 82.8 },
    { 2363.8, 4519.5, 82.8 },
    { 2381.8, 4518.0, 82.8 },
    { 2399.5, 4516.5, 82.8 },
    { 2411.5, 4515.2, 82.8 },
    { 2423.5, 4514.2, 82.8 },
    { 2441.5, 4512.8, 82.8 },
    { 2459.5, 4511.2, 82.8 },
    { 2477.2, 4509.5, 82.8 },
    { 2489.2, 4508.5, 82.8 },
    { 2501.2, 4507.5, 82.8 },
    { 2507.2, 4507.0, 82.8 },
    { 2519.2, 4506.0, 82.8 },
    { 2525.2, 4505.5, 82.8 },
    { 2531.0, 4504.8, 82.8 },
    { 2541.0, 4504.0, 82.8 },
    { 2550.8, 4503.2, 82.8 },
    { 2565.0, 4502.8, 82.8 },
    { 2578.2, 4501.5, 82.8 },
    { 2594.2, 4499.8, 82.8 },
    { 2610.2, 4498.0, 82.8 },
    { 2626.2, 4496.0, 82.8 },
    { 2642.0, 4493.5, 82.8 },
    { 2657.8, 4491.0, 82.8 },
    { 2673.5, 4488.0, 82.8 },
    { 2689.2, 4484.5, 82.8 },
    { 2705.0, 4480.8, 82.8 },
    { 2720.5, 4476.5, 82.8 },
    { 2735.8, 4472.0, 82.7 },
    { 2751.0, 4467.0, 82.7 },
    { 2766.2, 4461.5, 82.7 },
    { 2781.0, 4455.8, 82.7 },
    { 2796.0, 4449.8, 82.7 },
    { 2810.8, 4443.2, 82.6 },
    { 2825.5, 4436.5, 82.6 },
    { 2840.0, 4429.5, 82.6 },
    { 2855.5, 4421.8, 82.7 },
    { 2870.5, 4414.0, 82.7 },
    { 2885.5, 4406.0, 82.7 },
    { 2897.2, 4400.2, 82.7 },
    { 2911.5, 4393.0, 82.7 },
    { 2926.0, 4386.0, 82.4 },
    { 2940.8, 4379.2, 82.2 },
    { 2955.2, 4372.8, 82.1 },
    { 2970.0, 4366.5, 82.2 },
    { 2985.0, 4360.2, 82.6 },
    { 3000.0, 4354.5, 82.7 },
    { 3015.0, 4348.8, 82.8 },
    { 3030.0, 4343.5, 82.8 },
    { 3045.2, 4338.2, 82.6 },
    { 3060.5, 4333.2, 82.4 },
    { 3076.0, 4328.8, 82.5 },
    { 3091.5, 4324.2, 82.2 },
    { 3107.0, 4320.2, 82.0 },
    { 3122.5, 4316.2, 81.8 },
    { 3138.2, 4312.8, 81.4 },
    { 3154.0, 4309.5, 81.1 },
    { 3169.8, 4306.2, 80.8 },
    { 3185.5, 4303.5, 80.6 },
    { 3202.5, 4300.8, 80.3 },
    { 3218.2, 4298.5, 80.0 },
    { 3234.2, 4296.5, 79.8 },
    { 3241.0, 4295.8, 79.7 },
    { 3257.0, 4293.8, 79.7 },
    { 3265.0, 4293.0, 79.6 },
    { 3273.0, 4292.2, 79.5 },
    { 3281.0, 4291.5, 79.4 },
    { 3289.0, 4290.8, 79.4 },
    { 3297.0, 4290.0, 79.5 },
    { 3305.0, 4289.2, 79.6 },
    { 3313.0, 4288.5, 79.8 },
    { 3321.0, 4288.0, 79.9 },
    { 3329.0, 4287.2, 80.2 },
    { 3337.0, 4286.5, 80.3 },
    { 3345.0, 4286.0, 80.5 },
    { 3353.0, 4285.2, 80.6 },
    { 3361.0, 4284.8, 80.8 },
    { 3369.0, 4284.0, 81.1 },
    { 3377.0, 4283.5, 81.5 },
    { 3385.0, 4283.0, 81.8 },
    { 3393.2, 4282.2, 82.2 },
    { 3401.2, 4281.8, 82.2 },
    { 3409.2, 4281.0, 82.2 },
    { 3417.2, 4280.5, 82.1 },
    { 3425.2, 4279.8, 81.9 },
    { 3433.2, 4279.0, 81.8 },
    { 3440.5, 4278.5, 81.7 },
    { 3449.5, 4277.8, 81.7 },
    { 3457.2, 4277.0, 81.8 },
    { 3465.2, 4276.2, 81.8 },
    { 3473.2, 4275.5, 81.8 },
    { 3481.2, 4274.8, 81.6 },
    { 3489.2, 4274.0, 81.6 },
    { 3496.0, 4273.0, 81.5 },
    { 3504.2, 4272.2, 81.6 },
    { 3512.5, 4271.0, 81.8 },
    { 3520.8, 4269.8, 81.9 },
    { 3529.2, 4268.8, 82.0 },
    { 3536.5, 4267.8, 82.0 },
    { 3543.5, 4266.8, 82.0 },
    { 3547.8, 4266.0, 82.0 },
    { 3552.0, 4265.2, 82.0 },
    { 3556.5, 4264.5, 82.0 },
    { 3560.8, 4263.8, 82.0 },
    { 3565.8, 4262.5, 82.0 },
    { 3571.0, 4261.5, 82.0 },
    { 3581.2, 4259.5, 82.0 },
    { 3588.5, 4258.0, 82.1 },
    { 3596.0, 4256.5, 82.2 },
    { 3604.8, 4255.0, 82.2 },
    { 3613.5, 4253.2, 82.1 },
    { 3622.5, 4251.5, 82.0 },
    { 3631.2, 4249.5, 81.9 },
    { 3638.8, 4248.5, 81.9 },
    { 3646.2, 4247.2, 81.9 },
    { 3652.5, 4246.8, 82.0 },
    { 3658.5, 4246.2, 82.1 },
    { 3664.2, 4246.0, 82.2 },
    { 3670.2, 4245.5, 82.2 },
    { 3679.5, 4245.8, 82.1 },
    { 3686.5, 4247.0, 82.0 },
    { 3693.5, 4248.0, 81.8 },
    { 3700.8, 4249.8, 81.7 },
    { 3708.0, 4251.5, 81.6 },
    { 3715.0, 4253.5, 81.5 },
    { 3722.8, 4256.5, 81.5 },
    { 3731.2, 4260.2, 81.5 },
    { 3736.8, 4263.5, 81.6 },
    { 3743.8, 4267.2, 81.6 },
    { 3750.8, 4271.2, 81.6 },
    { 3757.8, 4275.5, 81.6 },
    { 3764.2, 4280.0, 81.7 },
    { 3770.8, 4284.8, 81.6 },
    { 3774.5, 4287.5, 81.6 },
    { 3778.5, 4289.5, 81.5 },
    { 3783.0, 4290.8, 81.2 },
    { 3787.5, 4290.8, 81.0 },
    { 3792.0, 4289.8, 80.6 },
    { 3798.0, 4286.8, 80.0 },
    { 3806.2, 4280.8, 79.0 },
    { 3814.0, 4275.5, 78.2 },
    { 3822.0, 4271.5, 77.5 },
    { 3830.8, 4269.0, 77.0 },
    { 3840.0, 4268.0, 76.7 },
    { 3851.2, 4269.2, 76.5 },
    { 3867.2, 4271.8, 76.4 },
    { 3883.0, 4273.2, 76.6 },
    { 3891.2, 4273.8, 76.8 },
    { 3899.0, 4273.8, 76.9 },
    { 3907.0, 4273.2, 77.2 },
    { 3918.0, 4272.2, 77.4 },
    { 3927.2, 4270.8, 77.6 },
    { 3938.8, 4268.8, 77.8 },
    { 3945.2, 4267.5, 78.0 },
    { 3962.5, 4265.0, 78.4 },
    { 3978.5, 4263.5, 77.8 },
    { 3994.5, 4263.0, 76.5 },
    { 4010.5, 4263.2, 74.8 },
    { 4026.2, 4264.8, 72.4 },
    { 4041.8, 4266.8, 69.8 },
    { 4057.2, 4269.8, 67.1 },
    { 4073.0, 4273.0, 65.8 },
    { 4088.5, 4276.5, 65.5 },
    { 4097.8, 4277.5, 65.5 },
    { 4106.8, 4277.5, 65.4 },
    { 4116.0, 4276.0, 65.1 },
    { 4124.8, 4273.8, 64.6 },
    { 4135.5, 4270.0, 63.7 },
    { 4150.0, 4263.5, 62.3 },
    { 4165.0, 4258.0, 61.2 },
    { 4180.5, 4254.0, 60.5 },
    { 4196.2, 4251.5, 59.9 },
    { 4212.2, 4250.2, 59.4 },
    { 4228.2, 4249.5, 59.0 },
    { 4244.2, 4249.2, 58.6 },
    { 4260.5, 4249.5, 58.2 },
    { 4276.5, 4250.2, 57.8 },
    { 4291.2, 4251.2, 57.4 },
    { 4307.5, 4252.0, 57.1 },
    { 4324.0, 4252.8, 56.8 },
    { 4340.5, 4252.2, 55.9 },
    { 4356.2, 4250.2, 55.1 },
    { 4372.0, 4247.2, 54.2 },
    { 4387.5, 4243.5, 53.1 },
    { 4403.0, 4239.5, 52.2 },
    { 4418.8, 4236.0, 51.3 },
    { 4434.5, 4233.0, 50.6 },
    { 4450.2, 4231.0, 50.1 },
    { 4466.2, 4230.2, 49.8 },
    { 4482.5, 4230.8, 49.7 },
    { 4498.5, 4231.2, 49.7 },
    { 4514.5, 4231.5, 49.7 },
    { 4530.5, 4231.2, 49.6 },
    { 4546.5, 4230.8, 49.5 },
    { 4562.5, 4230.0, 49.3 },
    { 4578.5, 4229.0, 49.2 },
    { 4594.5, 4227.8, 49.2 },
    { 4610.5, 4226.5, 49.2 },
    { 4626.5, 4225.2, 49.2 },
    { 4642.5, 4224.0, 49.1 },
    { 4658.5, 4223.0, 49.0 },
    { 4674.0, 4221.8, 49.1 },
    { 4689.0, 4220.5, 49.2 },
    { 4707.0, 4219.2, 49.4 },
    { 4721.8, 4218.2, 49.8 },
    { 4739.8, 4217.0, 50.2 },
    { 4754.8, 4216.0, 50.5 },
    { 4769.8, 4215.2, 50.9 },
    { 4787.8, 4214.8, 51.3 },
    { 4796.8, 4214.5, 51.5 },
    { 4811.8, 4214.2, 51.8 },
    { 4826.8, 4214.2, 52.2 },
    { 4844.8, 4214.2, 52.6 },
    { 4859.8, 4214.2, 52.9 },
    { 4874.8, 4214.2, 53.2 },
    { 4892.8, 4214.0, 53.5 },
    { 4907.8, 4213.5, 53.8 },
    { 4922.8, 4212.8, 54.1 },
}
local CARS, WALKERS = 6, 6
local LANE, EDGE = 2.7, 6.6 -- metres from the middle of the road
local CAR_SPEED = 13.0 -- m/s
local HEADING = 1.0 -- headings are radians here
local MIN_D, MAX_D, GONE_D = 110.0, 175.0, 205.0 -- past about 200 m the game puts cars to sleep
local CAR_MODELS = { "rancher", "emperor", "bobcatxl", "granger", "rebel", "mesa" }
local PED_MODELS = { "s_m_x_aa_farmworkerrural_00", "s_m_x_aa_farmworkerdairy_00", "a_m_m_myways_00", "a_m_m_aa_corporate_formal_mixed_high_00", "a_f_m_aa_corporate_formal_mixed_high_00" }

local WALK = "0x" .. "FFFFFFFF" .. "3F800000" -- time -1, speed 1.0

local on, tick, seq = true, 0, 0
local list, busy = {}, nil -- one thing is being made at a time
local made = { cars = 0, people = 0, removed = 0, failed = 0 }

local function log(fmt, ...) vise.log("vc2vi npcs: " .. string.format(fmt, ...)) end
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local function pos(h)
    local ok, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", h, true)
    if ok then return x, y, z end
    return nil
end
local function exists(h)
    local ok, e = call("ENTITY::DOES_ENTITY_EXIST", "h->b", h)
    return ok and e == true
end

-- the road as a line: distance along it for every point
local at = { 0 }
for i = 2, #ROAD do
    local a, b = ROAD[i - 1], ROAD[i]
    at[i] = at[i - 1] + math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
end
local LEN = at[#ROAD]
local function on_road(s, dir, side) -- point at s metres; dir 1 = east, -1 = west; side = metres to the right of the way it goes
    s = math.clamp(s, 0, LEN - 0.01)
    local lo, hi = 1, #ROAD
    while hi - lo > 1 do
        local m = (lo + hi) // 2
        if at[m] <= s then lo = m else hi = m end
    end
    local a, b = ROAD[lo], ROAD[hi]
    local t, n = (s - at[lo]) / (at[hi] - at[lo]), at[hi] - at[lo]
    local dx, dy = (b[1] - a[1]) / n * dir, (b[2] - a[2]) / n * dir
    return a[1] + (b[1] - a[1]) * t + dy * side, a[2] + (b[2] - a[2]) * t - dx * side, a[3] + (b[3] - a[3]) * t, math.atan2(-dx, dy)
end
local function nearest(x, y) -- where on the road is this?
    local best, bd = 0, math.huge
    for i, p in ipairs(ROAD) do
        local d = (p[1] - x) ^ 2 + (p[2] - y) ^ 2
        if d < bd then best, bd = at[i], d end
    end
    return best, math.sqrt(bd)
end

local function remove(o)
    if o.ped and exists(o.ped) then call("PED::DELETE_PED", "buf->", buffer.fromstring(o.ped)) end
    if o.car and exists(o.car) then call("VEHICLE::DELETE_VEHICLE", "buf->", buffer.fromstring(o.car)) end
    made.removed += 1
end

local function find_ped(x, y, z, hash)
    local out = buffer.create(16)
    local ok, found = call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", x, y, z, 6.0, true, true, out, false, false, false, false)
    if not ok or found ~= true then return nil end
    local h = buffer.readstring(out, 0, 16)
    local ok2, m = call("ENTITY::GET_ENTITY_MODEL", "h->u64", h)
    if ok2 and string.lower(tostring(m)) == string.lower(tostring(hash)) then return h end
    return nil
end

local function guide(o) -- a new short leg along the road
    local s, off = nearest(o.x, o.y)
    if o.car then
        if off > 40 then return false end
        local x, y, z = on_road(s + o.dir * 45, o.dir, LANE)
        call("TASK::TASK_VEHICLE_DRIVE_STRAIGHT_TO_POINT", "h,h,v3,f32,f32,i32,b->", o.ped, o.car, x, y, z, CAR_SPEED, 3.0, 0, false)
    else
        if off > 40 then return false end
        local x, y, z = on_road(s + o.dir * 25, o.dir, o.side)
        -- packed task record: target, {speed 1.0, time -1}, the rest zero
        call("TASK::TASK_GO_STRAIGHT_TO_COORD", "h,v3,u64,u64,u64,u64,u64,u64,u64,u64->", o.ped, x, y, z, WALK, "0x0", "0x0", "0x0", "0x0", "0x0", "0x0", "0x0")
    end
    return s > 60 and s < LEN - 60
end

local function count(kind)
    local n = 0
    for _, o in ipairs(list) do if o.kind == kind then n += 1 end end
    return n
end

local function begin(px, py)
    local kind = count("car") < CARS and "car" or count("walk") < WALKERS and "walk" or nil
    if not kind then return end
    local s0, off = nearest(px, py)
    if off > 250 then return end
    seq += 1
    local ahead = math.random() < 0.5 and 1 or -1
    local s = s0 + ahead * (MIN_D + math.random() * (MAX_D - MIN_D))
    if s < 80 or s > LEN - 80 then return end
    local dir = kind == "car" and -ahead or (math.random() < 0.5 and 1 or -1) -- cars come towards the player
    local side = kind == "car" and LANE or (math.random() < 0.5 and EDGE or -EDGE)
    local x, y, z, h = on_road(s, dir, side)
    if (x - px) ^ 2 + (y - py) ^ 2 < MIN_D * MIN_D then return end
    for _, o in ipairs(list) do if o.x and (o.x - x) ^ 2 + (o.y - y) ^ 2 < 400 then return end end
    busy = { kind = kind, dir = dir, side = side, x = x, y = y, z = z, h = h, t = 0, step = "load",
        ped_model = vise.mm3_64(PED_MODELS[seq % #PED_MODELS + 1]), car_model = kind == "car" and vise.mm3_64(CAR_MODELS[seq % #CAR_MODELS + 1]) or nil }
end

local function loaded(h)
    local ok, v = call("STREAMING::HAS_MODEL_LOADED", "u64->b", h)
    if ok and v == true then return true end
    if busy.t % 30 == 1 then call("STREAMING::REQUEST_MODEL", "u64->", h) end
    return false
end

local function make()
    local b = busy
    b.t += 1
    if b.t > 900 then
        log("%s: gave up at step %s", b.kind, b.step)
        made.failed += 1
        remove(b)
        busy = nil
        return
    end
    if b.step == "load" then
        if loaded(b.ped_model) and (not b.car_model or loaded(b.car_model)) then
            if b.car_model then
                call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", b.car_model, b.x, b.y, b.z + 1.0, b.h)
                b.step = "car"
            else
                call("VISE::_CREATE_PED", "u64,v3,f32->i32", b.ped_model, b.x, b.y, b.z + 1.2, b.h)
                b.step = "ped"
            end
        end
    elseif b.step == "car" then
        local ok, v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", b.x, b.y, b.z, 8.0, b.car_model, 70)
        if ok and type(v) == "string" and exists(v) then
            b.car = v
            call("ENTITY::SET_ENTITY_HEADING", "h,f32->", v, b.h)
            call("VEHICLE::SET_DISABLE_SUPERDUMMY", "h,b->", v, true) -- full physics far away too: the simple mode needs road nodes
            call("ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG", "h,b,b->", v, true, true)
            call("VEHICLE::SET_VEHICLE_ON_GROUND_PROPERLY", "h,b,i32,b->b", v, false, 0, false)
            call("VISE::_CREATE_PED", "u64,v3,f32->i32", b.ped_model, b.x + 3.0, b.y + 3.0, b.z + 1.2, b.h)
            b.step = "ped"
        end
    elseif b.step == "ped" then
        local p = find_ped(b.car and b.x + 3.0 or b.x, b.car and b.y + 3.0 or b.y, b.z + 1.0, b.ped_model)
        if p then
            b.ped = p
            call("PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS", "h,b->", p, true) -- keeps to its walk or drive
            if b.car then
                call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", p, b.car, -1)
                call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", b.car, true, true, false)
                made.cars += 1
            else
                made.people += 1
            end
            b.step, b.born = "live", tick
            table.insert(list, b)
            busy = nil
        end
    end
end

-- VI's drivers need road nodes, and there are none out here: the script holds each car to its lane and speed.
local function steer(o, px, py)
    local x, y = pos(o.car)
    if not x then return end
    local s = nearest(x, y)
    local tx, ty = on_road(s + o.dir * 16, o.dir, LANE)
    local want = math.atan2(-(tx - x), ty - y)
    o.head = o.head or o.h
    local turn = (want - o.head + math.pi) % (2 * math.pi) - math.pi
    o.head += math.clamp(turn, -0.03, 0.03)
    local fx, fy = -math.sin(o.head), math.cos(o.head)
    local goal = CAR_SPEED
    local function in_the_way(ox, oy, wide)
        local along, across = (ox - x) * fx + (oy - y) * fy, math.abs((ox - x) * fy - (oy - y) * fx)
        if along > 0 and along < 22 and across < wide then goal = math.min(goal, math.max(0, (along - 8) * 0.9)) end
    end
    in_the_way(px, py, 2.2)
    for _, q in ipairs(list) do if q ~= o and q.x then in_the_way(q.x, q.y, 1.9) end end
    o.speed = math.clamp(goal, (o.speed or 0) - 0.5, (o.speed or 0) + 0.12)
    if math.abs(turn) > 0.002 and o.speed > 1 then call("ENTITY::SET_ENTITY_HEADING", "h,f32->", o.car, o.head * HEADING) end
    call("VEHICLE::SET_VEHICLE_FORWARD_SPEED", "h,f32,b->", o.car, o.speed, false)
    o.x, o.y = x, y
    -- a car made far away can sleep (its physics waits for map collision that does not exist here): wake it
    if o.speed > 5 and (x - (o.mx or x + 9)) ^ 2 + (y - (o.my or y)) ^ 2 < 0.25 then
        o.still = (o.still or 0) + 1
        if o.still % 30 == 29 then
            made.woken = (made.woken or 0) + 1
            call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", o.car, false)
            call("PHYSICS::ACTIVATE_PHYSICS", "h->", o.car)
            local _, _, z = pos(o.car)
            call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", o.car, x + fx, y + fy, z + 0.25, false, false, false, 0.0)
        end
    else
        o.mx, o.my, o.still = x, y, 0
    end
end

vise.on_tick(function()
    tick += 1
    if vise.input.just_pressed("F12") then
        on = not on
        log(on and "on" or "off")
    end
    if tick < 1800 then return end
    if busy then make() end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    local px, py, pz = pos(me)
    if not px then return end
    for i, o in ipairs(list) do if o.car and (i + tick) % 2 == 0 then steer(o, px, py) end end
    if tick % 5 ~= 0 then return end
    local here = on and px > 1400 and px < 5500 and py > 3400 and py < 5300 and pz > 40
    if here and not busy and tick % 60 == 0 then begin(px, py) end
    -- one of them per pass
    local n = #list
    if n > 0 then
        local i = (tick // 5) % n + 1
        local o = list[i]
        local x, y, z = pos(o.car or o.ped)
        local keep = x ~= nil and exists(o.ped)
        if keep then
            o.x, o.y = x, y
            keep = here and (x - px) ^ 2 + (y - py) ^ 2 < GONE_D * GONE_D and z > 40
            if keep and tick - (o.told or -999) > 90 then
                o.told = tick
                keep = guide(o)
            end
        end
        if not keep then
            remove(o)
            table.remove(list, i)
        end
    end
    if tick % 600 == 0 and #list > 0 then
        local t = {}
        for _, o in ipairs(list) do if o.x then table.insert(t, string.format("%s %.0f %.0f", o.kind, o.x, o.y)) end end
        log("cars %d people %d made %d/%d removed %d failed %d woken %d: %s", count("car"), count("walk"), made.cars, made.people, made.removed, made.failed, made.woken or 0, table.concat(t, ", "))
    end
end)

vise.on_unload(function()
    for _, o in ipairs(list) do remove(o) end
    if busy then remove(busy) end
end)
