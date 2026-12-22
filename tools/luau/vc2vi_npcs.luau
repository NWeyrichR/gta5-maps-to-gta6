-- VC2VI: simple traffic on North Yankton's main road (test version).
-- Cars with a driver keep to the right lane; people walk along both sides. The route is GTA V's own road nodes (tools/gen_npcs.py).
-- Everything is made 110-175 m away from the player and removed past 205 m. F12 turns it on and off.
local ROAD = {
--ROAD--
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
