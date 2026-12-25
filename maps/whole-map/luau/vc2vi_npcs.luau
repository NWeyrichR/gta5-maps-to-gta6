-- VC2VI: simple traffic on several roads of a ported map.
-- Cars with a driver keep to the right lane; people walk along both sides. The routes are GTA V's own road nodes (tools/gen_npcs.py).
-- They start far away on the road, or nearer where the camera does not look. The game does not delete these cars, so a car that
-- is stuck or far away waits, hidden and with its driver, in the depot and is used again somewhere else. A car the player takes
-- (or whose driver is out or dead) is let go at once. F12 turns it on and off.
-- one entry per road, a row every 4 m: { points: x, y, z }, { ground at six places across }, { where these places are, flags }.
-- The places, metres to the right of the line, looking the way the points go: right lane, left lane, the same two for the other direction,
-- right edge, left edge. Lanes, one-way roads and the turning lane in the middle come from GTA V's road links.
-- Flags: 1 = cars go this way, 2 = cars go the other way, 4 = highway, 8 = people walk here, 16 = narrow track, 32 = junction (not on a highway),
-- 64 / 128 = nobody can walk on the right / left side here.
-- Written as differences from the row before, x, y and places in decimetres, heights in centimetres.
local STEP = 4
local ROADS = {}
for _, q in ipairs(require("vc2vi_roads_1")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_2")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_3")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_4")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_5")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_6")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_7")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_8")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_9")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_10")) do table.insert(ROADS, q) end
for _, q in ipairs(require("vc2vi_roads_11")) do table.insert(ROADS, q) end
local CARS, WALKERS, FAST_CARS = 13, 12, 22 -- FAST_CARS: near a highway
local CAR_SPEED, HIGHWAY_SPEED, JUNCTION_SPEED = 13.0, 29.0, 7.5 -- m/s
local HEADING = 1.0 -- headings are radians here
-- metres from the player: where they start in view of the camera, where they start behind it, where they are taken away
local SEEN = { car = { 260.0, 320.0 }, walk = { 170.0, 215.0 } }
local UNSEEN = { car = { 95.0, 200.0 }, walk = { 60.0, 150.0 } }
local GONE = { car = 345.0, walk = 240.0 }
local DEPOT = { 1300.0, -1200.0, 420.0 }
local CAR_MODELS = { "primo", "emperor", "minivan", "sultan", "buffalo", "stanier", "futo", "intruder", "bison", "baller2", "manana", "banshee", "penumbra", "bobcatxl", "speedo", "dominator", "granger", "mesa" }
local PED_MODELS = { "a_f_y_aa_skatewear_casual_mixed_mid_00", "a_m_x_aa_genpop_casual_mixed_mid_00", "a_f_x_aa_yoga_sport_mixed_mid_00", "a_m_m_aa_touristhigh_mixed_mixed_high_00", "a_f_x_ca_tourist_mixed_mixed_mid_00", "a_m_o_aa_tourist_mixed_mixed_high_00", "a_f_y_aa_genpop_casual_mixed_mid_00", "a_m_x_aa_beachpop_swim_mixed_mid_00", "a_m_x_aa_hiphop_casual_mixed_mid_00", "a_f_y_aa_streetwear_casual_mixed_mid_00" }

-- Mount Chiliad: no traffic. Now and then somebody on foot, and more rarely a Sanchez on its way up.
local WILD = { 0.0, 0.0, 0.0, 0.0, 9999.0 } -- x from, to, y from, to, above this height
local HIKER_WAIT, BIKE_WAIT = { 100.0, 260.0 }, { 300.0, 600.0 } -- seconds until the next one, at least and at most
local BIKE = vise.mm3_64("sanchez")
local next_hiker, next_bike = 0, 0

local TALL = 1.0 -- from the feet to the point the game calls the position
local WALK = "0x" .. "FFFFFFFF" .. "3F800000" -- time -1, speed 1.0

local on, tick, seq = true, 0, 0
local last_t = nil
local lastx, lasty, speed_now = nil, nil, 0 -- the player
local list, busy = {}, nil -- one thing is being made at a time
local made = { cars = 0, people = 0, removed = 0, failed = 0, noseat = 0, stuck = 0, orphans = 0, parked = 0 }
local pool, used = {}, 0 -- cars in the depot; how often one was used again
local trash, lost = {}, {} -- handles waiting to be really gone; places where a car was made but not found

local function log(fmt, ...) vise.log("vc2vi npcs: " .. string.format(fmt, ...)) end
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local clock = 0
local function now() -- seconds; the game's own timer (this Luau has no "os")
    local ok, t = call("MISC::GET_GAME_TIMER", "->i32")
    if ok and type(t) == "number" then clock = t / 1000 end
    return clock
end
local function pos(h)
    local ok, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", h, true)
    if ok then return x, y, z end
    return nil
end
local function exists(h)
    local ok, e = call("ENTITY::DOES_ENTITY_EXIST", "h->b", h)
    return ok and e == true
end

-- the roads as lines: distance along each for every point. pick() makes one of them the current road for all functions below.
local ROAD, GROUND, ACROSS, at, LEN, TURN, LIMIT, road_no
local R = {}
local function rows(text, unit)
    local out, last = {}, {}
    for _, row in ipairs(string.split(text, ";")) do
        local v = {}
        for i, n in ipairs(string.split(row, ",")) do
            last[i] = (last[i] or 0) + (tonumber(n) or 0)
            v[i] = last[i] / unit[i]
        end
        table.insert(out, v)
    end
    return out
end
local function read_road(k)
    local q = ROADS[k]
    local P, G, X = rows(q[1], { 10, 10, 100 }), rows(q[2], { 100, 100, 100, 100, 100, 100 }), rows(q[3], { 10, 10, 10, 10, 10, 10, 1 })
    local A, T = { 0 }, {}
    local box = { P[1][1], P[1][2], P[1][1], P[1][2] }
    for i, a in ipairs(P) do
        box = { math.min(box[1], a[1]), math.min(box[2], a[2]), math.max(box[3], a[1]), math.max(box[4], a[2]) }
        if i > 1 then A[i] = A[i - 1] + math.sqrt((a[1] - P[i - 1][1]) ^ 2 + (a[2] - P[i - 1][2]) ^ 2) end
        local b, c = P[math.max(i - 1, 1)], P[math.min(i + 1, #P)]
        T[i] = math.atan2(-(c[1] - b[1]), c[2] - b[2]) -- direction, so that it changes smoothly between the points
    end
    local fast = 0
    for _, x in ipairs(X) do if bit32.band(x[7], 4) > 0 then fast += 1 end end
    return { fast = fast > #X / 2, X = X, P = P, G = G, at = A, len = A[#P], T = T, box = box, L = { [1] = {}, [-1] = {} } }
end
local coming, coming_no = nil, nil -- a road that is read, but whose speeds are not known yet: only speed_road() sees it
local function pick(k)
    if k == road_no then return end
    local q = R[k] or coming_no == k and coming
    road_no, ROAD, GROUND, ACROSS, at, LEN, TURN, LIMIT = k, q.P, q.G, q.X, q.at, q.len, q.T, q.L
end
local function wrap(a) return (a + math.pi) % (2 * math.pi) - math.pi end
local function on_road(s, dir, side) -- point at s metres; dir 1 = east, -1 = west; side = metres to the right of the way it goes
    s = math.clamp(s, 0, LEN - 0.01)
    local lo, hi = 1, #ROAD
    while hi - lo > 1 do
        local m = (lo + hi) // 2
        if at[m] <= s then lo = m else hi = m end
    end
    local a, b = ROAD[lo], ROAD[hi]
    local t = (s - at[lo]) / (at[hi] - at[lo])
    local h = TURN[lo] + wrap(TURN[hi] - TURN[lo]) * t
    if dir < 0 then h += math.pi end
    return a[1] + (b[1] - a[1]) * t + math.cos(h) * side, a[2] + (b[2] - a[2]) * t + math.sin(h) * side, a[3] + (b[3] - a[3]) * t, wrap(h)
end
local function flag(s, bit) return bit32.band(ACROSS[math.clamp(math.floor(s / STEP + 0.5) + 1, 1, #ACROSS)][7], bit) > 0 end
local function wild(s) -- is this part of the current road up on the mountain? highways do not count
    local x, y, z = on_road(s, 1, 0)
    return x > WILD[1] and x < WILD[2] and y > WILD[3] and y < WILD[4] and z > WILD[5] and not flag(s, 4)
end
local function goes(s, dir) return flag(s, dir > 0 and 1 or 2) end -- may cars go this way here?
local COLUMN = { [1] = { 1, 2, 5, 6 }, [-1] = { 3, 4, 6, 5 } }
local function place(s, dir, lane) -- metres to the right of the line, seen the way it goes; lane 1 = right, 2 = left, 3 = right edge, 4 = left edge
    local f = math.clamp(s / STEP, 0, #ACROSS - 1.001)
    local i, col = math.floor(f), COLUMN[dir][lane]
    local a, b = ACROSS[i + 1][col], ACROSS[i + 2][col]
    return (a + (b - a) * (f - i)) * dir
end
local function height(i, x) -- of the ground at row i, x metres to the right of the line
    local X, G = ACROSS[i], GROUND[i]
    local lo, hi, zl, zh = -math.huge, math.huge, nil, nil
    for c = 1, 6 do
        local q = X[c]
        if q <= x and q > lo then lo, zl = q, G[c] end
        if q >= x and q < hi then hi, zh = q, G[c] end
    end
    if not zl then return zh elseif not zh then return zl elseif hi - lo < 0.05 then return zl end
    return zl + (zh - zl) * (x - lo) / (hi - lo)
end
local function ground(s, dir, side) -- height of the ground s metres along, side metres to the right of the way it goes
    local f = math.clamp(s / STEP, 0, #GROUND - 1.001)
    local i = math.floor(f)
    local a, b = height(i + 1, side * dir), height(i + 2, side * dir)
    return a + (b - a) * (f - i)
end
local function nearest(x, y, hint) -- where on the road is this? metres along it, metres away from it, metres to the right (looking east)
    local i0, i1 = 1, #ROAD - 1
    if hint then
        local m = math.floor(hint / STEP) + 1
        i0, i1 = math.clamp(m - 12, 1, #ROAD - 1), math.clamp(m + 12, 1, #ROAD - 1)
    end
    local best, bd, right = 0, math.huge, 0
    for i = i0, i1 do
        local a, b = ROAD[i], ROAD[i + 1]
        local dx, dy = b[1] - a[1], b[2] - a[2]
        local t = math.clamp(((x - a[1]) * dx + (y - a[2]) * dy) / math.max(dx * dx + dy * dy, 0.01), 0, 1)
        local ex, ey = x - a[1] - dx * t, y - a[2] - dy * t
        local d = ex * ex + ey * ey
        if d < bd then best, bd, right = at[i] + (at[i + 1] - at[i]) * t, d, ex * dy - ey * dx end
    end
    if hint and bd > 900 then return nearest(x, y) end
    bd = math.sqrt(bd)
    return best, bd, right < 0 and -bd or bd
end

-- how fast a car may go at every point: slow in the bends, and braking gently before them
local GRIP, BRAKE, PULL = 2.2, 2.5, 1.8 -- m/s2: sideways in a bend, slowing down, speeding up
local function speed_road(k)
pick(k)
for i = 1, #ROAD do
    local a, b = math.max(i - 2, 1), math.min(i + 2, #ROAD)
    local bend = math.abs(wrap(TURN[b] - TURN[a])) / math.max(at[b] - at[a], 1)
    local fast = bit32.band(ACROSS[i][7], 4) > 0
    local v = math.min(fast and HIGHWAY_SPEED or bit32.band(ACROSS[i][7], 16) > 0 and 10 or CAR_SPEED, math.sqrt((fast and 4.0 or GRIP) / math.max(bend, 0.0001)))
    if bit32.band(ACROSS[i][7], 32) > 0 then v = math.min(v, JUNCTION_SPEED) end
    LIMIT[1][i], LIMIT[-1][i] = v, v
end
for i = #ROAD - 1, 1, -1 do LIMIT[1][i] = math.min(LIMIT[1][i], math.sqrt(LIMIT[1][i + 1] ^ 2 + 2 * BRAKE * (at[i + 1] - at[i]))) end
for i = 2, #ROAD do LIMIT[-1][i] = math.min(LIMIT[-1][i], math.sqrt(LIMIT[-1][i - 1] ^ 2 + 2 * BRAKE * (at[i] - at[i - 1]))) end
end
local function limit(s, dir) return LIMIT[dir][math.clamp(math.floor(s / STEP + 0.5) + 1, 1, #ROAD)] end

-- The game may ignore the first delete (a car still being made, a person getting in): keep asking until the handle is gone.
local function kill(q)
    if not exists(q.h) then return true end
    call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", q.h, true, true)
    if q.n % 2 == 0 then
        call(q.car and "VEHICLE::DELETE_VEHICLE" or "PED::DELETE_PED", "buf->", buffer.fromstring(q.h))
    else
        call("ENTITY::DELETE_ENTITY", "buf->", buffer.fromstring(q.h))
    end
    q.n += 1
    return not exists(q.h)
end
local function drop(h, car)
    local q = { h = h, car = car, n = 0, at = now() }
    if not kill(q) then table.insert(trash, q) end
end
local function move(h, x, y, z) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", h, x, y, z, false, false, false, 0.0) end
local me, mycar, mytry -- the player, the car they use, the car they are getting into
local pls = {} -- the player, measured along every road
local pl = { s = 0, right = 99 } -- the same for the current road
local cam = { 0, 0, 0, 1 } -- where the camera is and looks
local function road_of(o) -- makes the road of this car or person the current one
    pick(o.road)
end
local function player_in(car) return car ~= nil and (car == mycar or car == mytry) end
local function unseen(x, y) -- behind the camera or well to the side of it
    local dx, dy = x - cam[1], y - cam[2]
    return dx * cam[3] + dy * cam[4] < 0.17 * math.sqrt(dx * dx + dy * dy)
end
local function dead(p)
    local ok, v = call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", p, true)
    return ok and v == true
end
local free = {} -- cars and people that are let go: { h, car }; taken away when the player is far off
local function let_go(h, car, road)
    if not h or not exists(h) then return end
    if car then
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", h, false)
        call("ENTITY::SET_ENTITY_COLLISION", "h,b,b->", h, true, true)
        call("VEHICLE::SET_VEHICLE_STEER_BIAS", "h,f32->", h, 0.0)
    else
        call("PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS", "h,b->", h, false)
    end
    table.insert(free, { h = h, car = car, road = road })
end
local function hold(h, away) -- in the depot: frozen, hidden, touches nothing
    call("ENTITY::SET_ENTITY_COLLISION", "h,b,b->", h, not away, true)
    call("ENTITY::SET_ENTITY_VISIBLE", "h,b->", h, not away)
    call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", h, away)
end
local function park(car, ped, model)
    if not exists(car) then return end
    if player_in(car) then return let_go(car, true) end -- never with the player in it
    if model == BIKE then -- the depot is for cars
        if ped then drop(ped, false) end
        return drop(car, true)
    end
    call("VEHICLE::SET_VEHICLE_FORWARD_SPEED", "h,f32,b->", car, 0.0, false)
    hold(car, true)
    if ped then call("ENTITY::SET_ENTITY_VISIBLE", "h,b->", ped, false) end
    move(car, DEPOT[1] + 12 * (made.parked % 12), DEPOT[2], DEPOT[3])
    made.parked += 1
    table.insert(pool, { car = car, ped = ped, model = model })
end
local function remove(o)
    if o.car then
        local in_it = o.ped and exists(o.ped) and select(2, call("PED::IS_PED_IN_VEHICLE", "h,h,b->b", o.ped, o.car, false)) == true
        if o.ped and not in_it then drop(o.ped, false) end
        park(o.car, in_it and o.ped or nil, o.car_model)
    elseif o.ped then
        drop(o.ped, false)
    end
    made.removed += 1
end
local function ours(h)
    for _, o in ipairs(list) do if o.car == h then return true end end
    for _, o in ipairs(pool) do if o.car == h then return true end end
    for _, o in ipairs(free) do if o.h == h then return true end end
    return busy ~= nil and busy.car == h
end
local function closest_car(x, y, z, r, model)
    local ok, v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", x, y, z, r, model or "0x0", 70)
    if ok and type(v) == "string" and exists(v) then return v end
    return nil
end
-- GTA VI fills Leonida's streets with parked cars, hundreds of them, under our ground. These switches keep them away; what our script makes is not touched. The first four count for one frame
local function no_leonida_cars()
    call("VEHICLE::SET_PARKED_VEHICLE_DENSITY_MULTIPLIER_THIS_FRAME", "f32->", 0.0)
    call("VEHICLE::SET_VEHICLE_DENSITY_MULTIPLIER_THIS_FRAME", "f32->", 0.0)
    call("VEHICLE::SET_RANDOM_VEHICLE_DENSITY_MULTIPLIER_THIS_FRAME", "f32->", 0.0)
    call("VEHICLE::SET_AMBIENT_VEHICLE_RANGE_MULTIPLIER_THIS_FRAME", "f32->", 0.0)
    if tick % 300 == 1 then call("VEHICLE::SET_ALL_VEHICLE_GENERATORS_ACTIVE_IN_AREA", "v3,v3,b,b->", -5000.0, -5000.0, -200.0, 8000.0, 9500.0, 900.0, false, true) end
end
-- GTA VI's story scripts keep putting empty cars on Leonida's streets, under our ground. One place of a 7 x 7 grid is looked at every 5 ticks; an empty car of a script's (population type 8), not ours, more than 12 m below the player goes away
local below = 0
local report = nil
local function clear_below(px, py, pz)
    below = (below + 1) % 49
    local ok, h = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", px + (below % 7 - 3) * 56, py + (below // 7 - 3) * 56, 4.0, 40.0, "0x0", 127)
    if not ok or type(h) ~= "string" or not exists(h) or ours(h) or player_in(h) then return end
    local _, _, z = pos(h)
    if not z or z > pz - 12 or z > 14 then return end
    local ok1, kind = call("ENTITY::GET_ENTITY_POPULATION_TYPE", "h->i32", h)
    local ok2, empty = call("VEHICLE::IS_VEHICLE_SEAT_FREE", "h,i32->b", h, -1)
    if ok1 and kind == 8 and ok2 and empty == true then
        made.below = (made.below or 0) + 1
        drop(h, true)
        below -= 1 -- there may be another one in the same place
    end
end
-- people and cars made by a script can arrive hidden, and the game may take them away again
local function own(h)
    call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", h, true, true)
    call("ENTITY::SET_ENTITY_VISIBLE", "h,b->", h, true)
    call("ENTITY::SET_ENTITY_ALPHA", "h,i32,b->", h, 255, false)
end
local function show(p) -- the game can hide a person again after it was made
    local ok, a = call("ENTITY::GET_ENTITY_ALPHA", "h->i32", p)
    local ok2, v = call("ENTITY::IS_ENTITY_VISIBLE", "h->b", p)
    if (ok and a ~= 255) or (ok2 and v ~= true) then
        made.hidden = (made.hidden or 0) + 1
        own(p)
    end
end
local function seated(p, car)
    local ok, v = call("PED::IS_PED_IN_VEHICLE", "h,h,b->b", p, car, false)
    return ok and v == true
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

-- The game drives and walks by itself: GTA V's road nodes are in its road network and GTA V's collision is in its list (plugin vc2vi_map).
-- So everybody reacts as in Leonida: brakes, honks, goes round, runs from a shot. The script only says how fast this road is.
local LOOK = 2.0 -- seconds a car looks ahead
local DRIVE = 786603 -- the usual style: stops for lights, cars and people, goes round what stands in the way
local function answer(fn, sig, ...) local ok, v = call(fn, sig, ...) return ok and v == true end
local function upset(p) return answer("PED::IS_PED_FLEEING", "h->b", p) or answer("PED::IS_PED_RESPONDING_TO_THREAT", "h->b", p) end
local function cruise(o) -- speed for the road the car is on now
    local best, off = nil, 14.0
    for k, q in pairs(R) do
        local b = q.box
        if o.x > b[1] - 14 and o.x < b[3] + 14 and o.y > b[2] - 14 and o.y < b[4] + 14 then
            pick(k)
            local s, d = nearest(o.x, o.y)
            if d < off then best, off, o.s = k, d, s end
        end
    end
    if not best then return o.fast or 11.0 end
    -- which way it goes along this road: from where it was the last time
    if o.last_road == best and math.abs(o.s - o.last_s) > 1.0 then o.way = o.s > o.last_s and 1 or -1
    elseif o.last_road ~= best then o.way = o.last_road == nil and o.dir or nil end
    o.last_road, o.last_s, o.road = best, o.s, best
    pick(best)
    if not o.way then return math.max(math.min(limit(o.s, 1), limit(o.s, -1)), 6.0) end -- it has just turned into this road
    if flag(o.s, 32) then -- for the log: how fast they are in a junction
        local _, now_ = call("ENTITY::GET_ENTITY_SPEED", "h->f32", o.car)
        now_ = tonumber(now_) or 0
        made.jn, made.jv, made.jmax = (made.jn or 0) + 1, (made.jv or 0) + now_, math.max(made.jmax or 0, now_)
    end
    -- the slowest place it reaches before it is asked again: so it brakes before the bend or the junction, not in it
    local v = limit(o.s, o.way)
    for d = 6, math.max(v, 8.0) * LOOK, 6 do v = math.min(v, limit(o.s + o.way * d, o.way)) end
    return math.max(v, 6.0)
end
-- People follow the footway of their road: GTA V's pavement, or the open ground beside the road where there is none (tools/gen_npcs.py).
-- Wandering by themselves needs the game's navigation mesh, which does not exist for this map: they stood where they were born.
local function footway(s, dir, lane) -- can one walk here, on this side?
    if s < 20 or s > LEN - 20 then return false end
    return flag(s, 8) and not flag(s, COLUMN[dir][lane] == 5 and 64 or 128)
end
local function walk_on(o)
    pick(o.road)
    local s = nearest(o.x, o.y)
    local free_ = function(d) return o.wild and s + o.dir * d > 20 and s + o.dir * d < LEN - 20 or footway(s + o.dir * d, o.dir, o.lane) end
    if not (free_(4) and free_(8) and free_(12)) then -- the footway ends: back the way they came, on the same side
        o.dir, o.lane = -o.dir, 7 - o.lane
        if not (free_(4) and free_(8) and free_(12)) then return false end
    end
    local to = s + o.dir * 12
    local side = place(to, o.dir, o.lane)
    local x, y = on_road(to, o.dir, side)
    o.gx, o.gy = x, y
    call("TASK::TASK_GO_STRAIGHT_TO_COORD", "h,v3,u64,u64,u64,u64,u64,u64,u64,u64->", o.ped, x, y, ground(to, o.dir, side) + TALL, WALK, "0x0", "0x0", "0x0", "0x0", "0x0", "0x0", "0x0")
    return true
end
local function set_off(o) -- what they do from now on
    call("PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS", "h,b->", o.ped, false)
    if o.car then
        o.fast = cruise(o)
        call("TASK::TASK_VEHICLE_DRIVE_WANDER", "h,h,f32,i32,i32->", o.ped, o.car, o.fast, DRIVE, 0)
    else
        walk_on(o)
    end
end
local function look_after(o) -- now and then; false = take it away when nobody looks
    if upset(o.ped) then o.still = nil made.upset = (made.upset or 0) + 1 return true end
    local _, v = call("ENTITY::GET_ENTITY_SPEED", "h->f32", o.car or o.ped)
    if (tonumber(v) or 0) > 0.4 then
        o.still = nil
        if o.car then
            local fast = cruise(o)
            if math.abs(fast - (o.fast or 0)) > 1.5 then
                o.fast = fast
                call("TASK::SET_DRIVE_TASK_CRUISE_SPEED", "h,f32->", o.ped, fast)
            end
        elseif not o.gx or (o.x - o.gx) ^ 2 + (o.y - o.gy) ^ 2 < 25 then
            if not walk_on(o) then o.stuck = true end
        end
        return true
    end
    if not o.car and o.still and now() - o.still > 2 then walk_on(o) end
    o.still = o.still or now()
    local t = now() - o.still
    if t > 12 and not o.again then o.again = true set_off(o) end -- the scare is over, or they lost their way
    if t > 40 then o.stuck = true end
    return true
end

local function count(kind)
    local n = 0
    for _, o in ipairs(list) do if o.kind == kind then n += 1 end end
    return n
end

-- a road near the player that has room, the nearest one most often
local function choose(px, py)
    local best, bw = nil, 0
    for k, q in pairs(R) do
        local b = q.box
        if px > b[1] - 250 and px < b[3] + 250 and py > b[2] - 250 and py < b[4] + 250 then
            pick(k)
            local _, off = nearest(px, py)
            local w = off < 250 and math.random() / (40 + off) * (q.fast and 3 or 1) or 0
            if w > bw then best, bw = k, w end
        end
    end
    return best
end
local many = CARS
local function begin(px, py)
    many = CARS
    for _, q in pairs(R) do
        local b = q.box
        if q.fast and px > b[1] - 150 and px < b[3] + 150 and py > b[2] - 150 and py < b[4] + 150 then many = FAST_CARS break end
    end
    local c, w = count("car") < many, count("walk") < WALKERS
    local kind = c and (seq % 2 == 0 or not w) and "car" or w and "walk" or nil
    if not kind then return end
    local k = choose(px, py)
    if not k then return end
    pick(k)
    local s0 = nearest(px, py)
    seq += 1
    local ahead = math.random() < 0.5 and 1 or -1
    local near = UNSEEN[kind]
    local s = s0 + ahead * (near[1] + math.random() * (near[2] - near[1]))
    local hx, hy = on_road(s, 1, 0)
    if not unseen(hx, hy) then
        local far = SEEN[kind]
        s = s0 + ahead * (far[1] + math.random() * (far[2] - far[1]))
        near = far
    end
    if s < 80 or s > LEN - 80 then return end
    local dir = kind == "car" and -ahead or (math.random() < 0.5 and 1 or -1) -- cars come towards the player
    if kind == "car" and not goes(s, dir) then -- one way: from behind, or going away in front of a player who drives
        dir = -dir
        if not goes(s, dir) or speed_now < 8 and math.random() < 0.7 then return end
    elseif kind == "car" and speed_now > 12 and math.random() < 0.4 and goes(s, -dir) then dir = -dir end
    local up = wild(s)
    if up then
        for _, o in ipairs(list) do if o.wild and o.kind == kind then return end end -- one at a time
        local t, wait = now(), kind == "walk" and HIKER_WAIT or BIKE_WAIT
        if t < (kind == "walk" and next_hiker or next_bike) then return end
        if kind == "car" then
            local _, _, za = on_road(s - 60, 1, 0)
            local _, _, zb = on_road(s + 60, 1, 0)
            dir = zb > za and 1 or -1 -- the bike goes up
            if not goes(s, dir) then return end
        end
        t += wait[1] + math.random() * (wait[2] - wait[1])
        if kind == "walk" then next_hiker = t else next_bike = t end
    elseif kind == "car" then
        for d = 60, 420, 60 do -- not towards the mountain
            if wild(s + dir * d) then
                dir = -dir
                if not goes(s, dir) or wild(s + dir * 200) then return end
                break
            end
        end
    end
    if kind == "walk" and not up and not flag(s, 8) then return end
    local lane = kind == "car" and (math.random() < 0.6 and 1 or 2) or (math.random() < 0.5 and 3 or 4)
    if kind == "walk" and not up and not (footway(s, dir, lane) and footway(s + dir * 12, dir, lane)) then return end
    local side = place(s, dir, lane)
    local x, y, _, h = on_road(s, dir, side)
    local z = ground(s, dir, side)
    if (x - px) ^ 2 + (y - py) ^ 2 < (near[1] * 0.8) ^ 2 then return end -- the road can bend back
    for _, o in ipairs(list) do
        local room = kind == "walk" and 400 or many == FAST_CARS and (o.dir ~= dir or o.lane ~= lane) and 200 or 1225 -- another lane needs less room
        if o.kind == kind and o.x and (o.x - x) ^ 2 + (o.y - y) ^ 2 < room then return end
    end
    if kind == "car" then
        if #lost > 0 and #pool == 0 then return end -- one is still on its way
        local v = closest_car(x, y, z, 14.0)
        if v then -- never on top of another car
            made.full = (made.full or 0) + 1
            local vx, vy, vz = pos(v)
            log("place %.0f %.0f taken by a car at %.0f %.0f %.0f, ours %s", x, y, vx or 0, vy or 0, vz or 0, tostring(ours(v)))
            return
        end
    end
    local old
    while kind == "car" and not up and #pool > 0 and not old do
        old = table.remove(pool, 1)
        if not exists(old.car) then old = nil end
    end
    busy = { road = k, kind = kind, dir = dir, lane = lane, side = side, s = s, x = x, y = y, z = z, h = h, t = 0, step = "load",
        ped_model = vise.mm3_64(PED_MODELS[seq % #PED_MODELS + 1]), car_model = kind == "car" and vise.mm3_64(CAR_MODELS[seq // 2 % #CAR_MODELS + 1]) or nil }
    if up then
        busy.wild = true
        if kind == "car" then busy.car_model = BIKE end
        log("on the mountain: %s at %.0f %.0f %.0f", kind == "car" and "a Sanchez" or "a hiker", x, y, z)
    end
    if old then
        used += 1
        busy.car, busy.ped, busy.step = old.car, old.ped, "again"
        busy.car_model = old.model -- it is still the car it was
    end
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
        if b.step == "car" then table.insert(lost, { x = b.x, y = b.y, z = b.z, model = b.car_model, n = 0 }) end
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
                call("VISE::_CREATE_PED", "u64,v3,f32->i32", b.ped_model, b.x, b.y, b.z + TALL, b.h)
                b.step = "ped"
            end
        end
    elseif b.step == "again" then -- a car from the depot
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", b.car, false)
        move(b.car, b.x, b.y, b.z + 1.0)
        call("ENTITY::SET_ENTITY_HEADING", "h,f32->", b.car, b.h)
        hold(b.car, false)
        own(b.car)
        call("VEHICLE::SET_VEHICLE_ON_GROUND_PROPERLY", "h,b,i32,b->b", b.car, false, 0, false)
        if b.ped and seated(b.ped, b.car) then
            b.step, b.t0 = "seat", b.t
        elseif loaded(b.ped_model) then
            call("VISE::_CREATE_PED", "u64,v3,f32->i32", b.ped_model, b.x + 3.0, b.y + 3.0, b.z + 1.2, b.h)
            b.step = "ped"
        end
    elseif b.step == "car" then
        local v = closest_car(b.x, b.y, b.z, b.t > 120 and 30.0 or 8.0, b.car_model)
        if v and not ours(v) then
            b.car = v
            own(v)
            call("ENTITY::SET_ENTITY_HEADING", "h,f32->", v, b.h)
            call("VEHICLE::SET_VEHICLE_ON_GROUND_PROPERLY", "h,b,i32,b->b", v, false, 0, false)
            call("VISE::_CREATE_PED", "u64,v3,f32->i32", b.ped_model, b.x + 3.0, b.y + 3.0, b.z + 1.2, b.h)
            b.step = "ped"
        end
    elseif b.step == "ped" then
        local p = find_ped(b.car and b.x + 3.0 or b.x, b.car and b.y + 3.0 or b.y, b.z + 1.0, b.ped_model)
        if p then
            b.ped = p
            own(p)
            call("PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS", "h,b->", p, true) -- until they are on their way
            if b.car then
                call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", p, b.car, -1)
                b.step, b.t0 = "seat", b.t
                return
            end
            made.people += 1
            move(p, b.x, b.y, b.z + TALL)
            b.step, b.born = "live", tick
            set_off(b)
            table.insert(list, b)
            busy = nil
        end
    elseif b.step == "seat" then -- a car only drives with somebody in it
        if seated(b.ped, b.car) then
            own(b.ped)
            call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", b.car, true, true, false)
            made.cars += 1
            b.step, b.born = "live", tick
            set_off(b)
            table.insert(list, b)
            busy = nil
        elseif b.t - b.t0 > 240 then
            made.noseat += 1
            log("car: the driver did not get in")
            remove(b)
            busy = nil
        elseif (b.t - b.t0) % 40 == 39 then
            call((b.t - b.t0) % 80 == 39 and "TASK::TASK_WARP_PED_INTO_VEHICLE" or "PED::SET_PED_INTO_VEHICLE", "h,h,i32->", b.ped, b.car, -1)
        end
    end
end

-- Only the roads near the player are read: all roads of a city do not fit in the memory a script may have (16 MB), and
-- close to that limit the game stood still for many seconds. Each road's text starts with its box, so that far ones stay text.
local BOX = {}
for k, q in ipairs(ROADS) do
    local b = string.split(q[4], ",")
    BOX[k] = { tonumber(b[1]), tonumber(b[2]), tonumber(b[3]), tonumber(b[4]) }
end
local NEAR, FAR = 500.0, 800.0 -- metres from a road's box: read it, forget it (cars go at 345)
local function box_off(b, x, y)
    return math.max(b[1] - x, x - b[3], b[2] - y, y - b[4], 0)
end
local function in_use(k)
    if busy and busy.road == k then return true end
    for _, o in ipairs(list) do if o.road == k then return true end end
    return false
end
-- true = this tick was used up: a road was read, or its speeds were worked out
local function roads_near(px, py)
    if coming then
        speed_road(coming_no)
        R[coming_no] = coming
        coming, coming_no = nil, nil
        return true
    end
    for k in pairs(R) do
        if box_off(BOX[k], px, py) > FAR and not in_use(k) then
            R[k] = nil
            if road_no == k then road_no = nil end
            break -- one at a time
        end
    end
    local best, off = nil, NEAR
    for k, b in ipairs(BOX) do
        if not R[k] then
            local d = box_off(b, px, py)
            if d < off then best, off = k, d end
        end
    end
    if not best then return false end
    coming, coming_no = read_road(best), best
    return true
end
local turn_of = 0 -- whose turn it is in the list
vise.on_tick(function()
    tick += 1
    if vise.input.just_pressed("F12") then
        on = not on
        log(on and "on" or "off")
    end
    no_leonida_cars()
    if tick < 1800 then return end
    local _, m = call("PLAYER::PLAYER_PED_ID", "->h")
    me = m
    local px, py, pz = pos(me)
    local ok1, v1 = call("PED::GET_VEHICLE_PED_IS_USING", "h,b->h", me, false)
    local ok2, v2 = call("PED::GET_VEHICLE_PED_IS_ENTERING", "h->h", me)
    -- "none" comes back as an empty handle, not as nil
    mycar, mytry = ok1 and exists(v1) and v1 or nil, ok2 and exists(v2) and v2 or nil
    local ok3, cx, cy = call("CAMERA::GET_GAMEPLAY_CAM_COORD", "->v3")
    local ok4, _, _, rz = call("CAMERA::GET_GAMEPLAY_CAM_ROT", "i32->v3", 2)
    if ok3 and ok4 then cam = { cx, cy, -math.sin(rz), math.cos(rz) } end
    if busy then make() end
    if not px then return end
    if (coming or tick % 10 == 0) and roads_near(px, py) then return end
    local t = now()
    local dt = math.clamp(t - (last_t or t), 0, 0.1)
    last_t = t
    local moved = lastx and dt > 0 and math.sqrt((px - lastx) ^ 2 + (py - lasty) ^ 2) / dt or 0
    lastx, lasty = px, py
    speed_now = speed_now * 0.9 + moved * 0.1
    for i = #list, 1, -1 do
        local o = list[i]
        if o.car then
            if o.car == mycar then -- theirs now
                made.taken = (made.taken or 0) + 1
                log("the player takes a car at %.0f %.0f", px, py)
                table.remove(list, i)
                let_go(o.car, true)
                let_go(o.ped, false, o.road)
            end
        end
    end
    if tick % 5 == 0 then clear_below(px, py, pz) end
    if tick % 20 == 0 then
        for i = #free, 1, -1 do -- let go: left alone until the player is far off
            local f = free[i]
            local x, y = pos(f.h)
            if not x or not exists(f.h) then
                table.remove(free, i)
            elseif not player_in(f.h) and (x - px) ^ 2 + (y - py) ^ 2 > 180 ^ 2 and unseen(x, y) then
                table.remove(free, i)
                if f.car then park(f.h, nil) else drop(f.h, false) end
            end
        end
        for i = #trash, 1, -1 do
            local q = trash[i]
            local gone = kill(q)
            if gone or q.n > 60 then
                log("%s %s after %d tries, %.1f s", q.car and "car" or "person", gone and "gone" or "NOT gone", q.n, now() - q.at)
                table.remove(trash, i)
            end
        end
        for i = #lost, 1, -1 do -- a car that turned up late has no driver: away with it
            local q = lost[i]
            q.n += 1
            local v = closest_car(q.x, q.y, q.z, 30.0, q.model)
            if v and not ours(v) then
                made.orphans += 1
                own(v)
                park(v, nil)
                table.remove(lost, i)
            elseif q.n > 30 then
                table.remove(lost, i)
            end
        end
    end
    if tick % 5 ~= 0 then return end
    local here = on and px > -500 and px < 3100 and py > -2700 and py < 1000 and pz > -3
    if here and not busy and tick % (many == FAST_CARS and 10 or 30) == 0 then
        for _ = 1, many == FAST_CARS and 4 or 1 do -- a highway empties fast: several places are tried
            if not busy then begin(px, py) end
        end
    end
    -- a few of them per pass: a car has to hear in time that a bend is coming
    for pass = 1, math.min(3, #list) do
        turn_of = turn_of % #list + 1
        local i = turn_of
        local o = list[i]
        local x, y, z = pos(o.car or o.ped)
        local keep = x ~= nil and exists(o.ped) and not o.stuck
        if keep and (dead(o.ped) or o.car and not seated(o.ped, o.car)) then
            -- pulled out, got out or dead: a car must not go on by itself, and nothing vanishes in front of the player
            made.noseat += 1
            table.remove(list, i)
            let_go(o.car, true)
            let_go(o.ped, false, o.road)
            return
        end
        if o.stuck and not unseen(x or 0, y or 0) then
            o.stuck, keep = false, x ~= nil and exists(o.ped)
            o.since = now()
        end
        if o.stuck then
            made.stuck += 1
            log("stuck: %.0f %.0f speed %.1f, %.0f m away", x or 0, y or 0, o.speed or 0, x and math.sqrt((x - px) ^ 2 + (y - py) ^ 2) or -1)
        end
        if keep then
            o.x, o.y = x, y
            keep = here and (x - px) ^ 2 + (y - py) ^ 2 < GONE[o.kind] ^ 2 and z > -3
            if keep and o.car and not o.wild then -- a car that strayed up the mountain goes when nobody looks
                road_of(o)
                if wild(o.s or nearest(x, y)) and (unseen(x, y) or (x - px) ^ 2 + (y - py) ^ 2 > 200 ^ 2) then keep = false end
            end
            if keep and tick - (o.told or -999) > 30 then
                o.told = tick
                show(o.ped)
                keep = look_after(o)
            end
        end
        if not keep then
            remove(o)
            table.remove(list, i)
        end
    end
    -- the report: one of ours each tick. All in one tick passes the 120000 steps a callback may take where roads are long, and VISE then stops the whole script
    if tick % 600 == 0 and #list > 0 then report = { left = table.clone(list), t = {} } end
    local o = report and table.remove(report.left)
    if o then
        if o.x and exists(o.car or o.ped) then
            road_of(o)
            local along, _, right = nearest(o.x, o.y)
            local side = place(along, o.dir, o.lane)
            local _, _, z = pos(o.car or o.ped)
            local _, speed = call("ENTITY::GET_ENTITY_SPEED", "h->f32", o.car or o.ped)
            -- place, height above the ground, speed in m/s, metres beside its lane
            table.insert(report.t, string.format("%s %.0f %.0f %+.1f v%.0f lane%s %+.1f", o.kind, o.x, o.y, (z or 0) - ground(along, o.dir, side), tonumber(speed) or -1, tostring(o.lane), right * o.dir - side))
        end
    elseif report then
        local t = report.t
        report = nil
        if made.jn then log("junctions: %d times, mean %.1f m/s, fastest %.1f", made.jn, made.jv / made.jn, made.jmax) end
        log("cars %d people %d made %d/%d removed %d failed %d noseat %d stuck %d orphans %d trash %d upset %d hidden %d taken %d hits %d passes %d free %d depot %d again %d below %d: %s", count("car"), count("walk"), made.cars, made.people, made.removed, made.failed,
            made.noseat, made.stuck, made.orphans, #trash, made.upset or 0, made.hidden or 0, made.taken or 0, made.hits or 0, made.passes or 0, #free, #pool, used, made.below or 0, "")
        for i = 1, #t, 4 do log("  %s", table.concat(t, ", ", i, math.min(i + 3, #t))) end -- VISE cuts long lines
    end
end)

vise.on_unload(function()
    for _, o in ipairs(list) do remove(o) end
    for _, f in ipairs(free) do if not f.car then drop(f.h, false) end end
    if busy then remove(busy) end
end)
