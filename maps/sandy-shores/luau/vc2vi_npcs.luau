-- VC2VI: simple traffic on several roads of a ported map.
-- Cars with a driver keep to the right lane; people walk along both sides. The routes are GTA V's own road nodes (tools/gen_npcs.py).
-- They start far away on the road, or nearer where the camera does not look. The game does not delete these cars, so a car that
-- is stuck or far away waits, hidden and with its driver, in the depot and is used again somewhere else. A car the player takes
-- (or whose driver is out or dead) is let go at once. F12 turns it on and off.
-- one entry per road, a row every 4 m: { points: x, y, z }, { ground at six places across }, { where these places are, flags }.
-- The places, metres to the right of the line, looking the way the points go: right lane, left lane, the same two for the other direction,
-- right edge, left edge. Lanes, one-way roads and the turning lane in the middle come from GTA V's road links.
-- Flags: 1 = cars go this way, 2 = cars go the other way, 4 = highway, 8 = people walk here, 16 = narrow track.
-- Written as differences from the row before, x, y and places in decimetres, heights in centimetres.
local STEP = 4
local ROADS = {}
--ROADS--
local CARS, WALKERS, FAST_CARS = 9, 8, 15 -- FAST_CARS: near a highway
local CAR_SPEED, HIGHWAY_SPEED = 13.0, 29.0 -- m/s
local HEADING = 1.0 -- headings are radians here
-- metres from the player: where they start in view of the camera, where they start behind it, where they are taken away
local SEEN = { car = { 260.0, 320.0 }, walk = { 170.0, 215.0 } }
local UNSEEN = { car = { 95.0, 200.0 }, walk = { 60.0, 150.0 } }
local GONE = { car = 345.0, walk = 240.0 }
-- From about 130 m on the game puts cars to sleep: out there the script moves them along the road itself, without physics.
local GLIDE_IN, GLIDE_OUT = 108.0, 120.0
local DEPOT = { 3500.0, 4400.0, 420.0 }
local CAR_MODELS = { "rancher", "emperor", "bobcatxl", "granger", "rebel", "mesa" }
local PED_MODELS = { "s_m_x_aa_farmworkerrural_00", "s_m_x_aa_farmworkerdairy_00", "a_m_m_myways_00", "a_m_m_aa_corporate_formal_mixed_high_00", "a_f_m_aa_corporate_formal_mixed_high_00" }

-- Mount Chiliad: no traffic. Now and then somebody on foot, and more rarely a Sanchez on its way up.
local WILD = { 1600.0, 4000.0, 4750.0, 6500.0, 55.0 } -- x from, to, y from, to, above this height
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
    R[k] = { fast = fast > #X / 2, X = X, P = P, G = G, at = A, len = A[#P], T = T, box = box, L = { [1] = {}, [-1] = {} } }
end
local function pick(k)
    if k == road_no then return end
    local q = R[k]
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
    LIMIT[1][i], LIMIT[-1][i] = v, v
end
for i = #ROAD - 1, 1, -1 do LIMIT[1][i] = math.min(LIMIT[1][i], math.sqrt(LIMIT[1][i + 1] ^ 2 + 2 * BRAKE * (at[i + 1] - at[i]))) end
for i = 2, #ROAD do LIMIT[-1][i] = math.min(LIMIT[-1][i], math.sqrt(LIMIT[-1][i - 1] ^ 2 + 2 * BRAKE * (at[i] - at[i - 1]))) end
end
local function limit(s, dir) return LIMIT[dir][math.clamp(math.floor(s / STEP + 0.5) + 1, 1, #ROAD)] end
local function stop_for(gap, v) return math.sqrt((v or 0) ^ 2 + 2 * 3.0 * math.max(gap, 0)) end -- speed that still slows down to v within gap metres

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
    pl = pls[o.road] or pl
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

local function guide(o) -- a new short leg along the road
    road_of(o)
    local s, off = nearest(o.x, o.y)
    if off > 40 then return false end
    if o.car then
        if not o.glide and not o.parked then
            local x, y, z = on_road(s + o.dir * 15, o.dir, place(s + o.dir * 15, o.dir, o.lane))
            call("TASK::TASK_VEHICLE_DRIVE_STRAIGHT_TO_POINT", "h,h,v3,f32,f32,i32,b->", o.ped, o.car, x, y, z, limit(s, o.dir), 3.0, 0, false)
        end
    else
        -- People out here have no physics: they go in a straight line to the target, height included. So the target is a
        -- point close by, at the height of the hips above the real ground.
        local side = place(s + o.dir * 9, o.dir, o.lane)
        if not o.wild and not flag(s + o.dir * 9, 8) then return false end -- out of town: nobody walks there
        local x, y = on_road(s + o.dir * 9, o.dir, side)
        -- packed task record: target, {speed 1.0, time -1}, the rest zero
        call("TASK::TASK_GO_STRAIGHT_TO_COORD", "h,v3,u64,u64,u64,u64,u64,u64,u64,u64->", o.ped, x, y, ground(s + o.dir * 9, o.dir, side) + TALL, WALK, "0x0", "0x0", "0x0", "0x0", "0x0", "0x0", "0x0")
    end
    return o.car ~= nil and s > 12 and s < LEN - 12 or s > 60 and s < LEN - 60
end

-- Where a road ends or its lane stops (two carriageways become one road) the car goes on along the road that takes over there.
local function hand_over(o)
    local s, dir, from = o.s, o.dir, o.road
    local left = dir > 0 and LEN - s or s
    if left > 26 and goes(s + dir * 14, dir) then return end
    local x, y, _, h = on_road(s, dir, place(s, dir, o.lane))
    local best, bd = nil, 7.0
    for k, q in ipairs(R) do
        local b = q.box
        if k ~= from and x > b[1] - 20 and x < b[3] + 20 and y > b[2] - 20 and y < b[4] + 20 then
            pick(k)
            local t = nearest(x, y)
            for _, d in ipairs({ 1, -1 }) do
                local rest = d > 0 and LEN - t or t
                if rest > 60 and goes(t, d) and goes(t + d * 20, d) and (o.wild or not wild(t + d * 40)) then
                    for lane = 1, 2 do
                        local ex, ey, _, eh = on_road(t, d, place(t, d, lane))
                        local far = math.sqrt((ex - x) ^ 2 + (ey - y) ^ 2)
                        if far < bd and math.abs(wrap(eh - h)) < 0.45 then best, bd = { k, t, d, lane }, far end
                    end
                end
            end
        end
    end
    if best then
        made.handed = (made.handed or 0) + 1
        pick(best[1])
        o.road, o.s, o.dir, o.lane, o.pass = best[1], best[2], best[3], best[4], nil
        local _, _, right = nearest(x, y, o.s)
        o.lat = right * o.dir
        pls[o.road] = nil
        pick(from)
    end
end

local function count(kind)
    local n = 0
    for _, o in ipairs(list) do if o.kind == kind then n += 1 end end
    return n
end

-- a road near the player that has room, the nearest one most often
local function choose(px, py)
    local best, bw = nil, 0
    for k, q in ipairs(R) do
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
    for _, q in ipairs(R) do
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
            own(p)
            call("PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS", "h,b->", p, true) -- keeps to its walk or drive
            if b.car then
                call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", p, b.car, -1)
                b.step, b.t0 = "seat", b.t
                return
            end
            made.people += 1
            move(p, b.x, b.y, b.z + TALL)
            call("ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG", "h,b,b->", p, true, true)
            b.step, b.born = "live", tick
            table.insert(list, b)
            busy = nil
        end
    elseif b.step == "seat" then -- a car only drives with somebody in it
        if seated(b.ped, b.car) then
            own(b.ped)
            call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", b.car, true, true, false)
            made.cars += 1
            b.step, b.born = "live", tick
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

-- VI's drivers need road nodes, and there are none out here: the script holds each car to its lane and speed.
local AXLE = 1.4 -- metres from the back wheels to the middle
local ride = {} -- model -> height of a car's position above the road, measured; it goes on learning from the ones that drive
for k, v in pairs({ ["0x1226EFAFEE3CCE80"] = 0.575, ["0x5003005B5D442414"] = 0.730, ["0x8DB3B5E206EACA67"] = 0.505, ["0xE6D023B848F1A02C"] = 0.525, ["0xFDC2384703533C75"] = 0.612 }) do
    for _, name in ipairs(CAR_MODELS) do
        local m = vise.mm3_64(name)
        if tostring(m) == k then ride[m] = v end
    end
end
local function beside(o, s) -- where a car goes to pass: the other lane of its own side, else the lane of the other direction
    local a, b = place(s, o.dir, 1), place(s, o.dir, 2)
    if a - b > 2 then return o.lane == 1 and b or a end
    if goes(s, -o.dir) then return -place(s, -o.dir, 1) end
    return a - 3.5
end
local function clear_ahead(o) -- the speed that is safe here: bends, the player, cars in front, all measured along the road
    local goal = limit(o.s, o.dir)
    if goal > 20 then goal *= (o.lane == 2 and 1.1 or 0.95) * (0.94 + 0.12 * (o.x and (o.road * 7 + (o.born or 0)) % 10 / 10 or 0.5)) end
    local v = o.speed or 0
    local far = math.max(60, 25 + v * v / 5)
    local gap = (pl.s - o.s) * o.dir
    local mine = place(o.s, o.dir, o.lane)
    if o.pass then goal, mine = math.min(goal, 5), beside(o, o.s) end -- round something, slowly
    if gap > 0 and gap < far and math.abs(pl.right * o.dir - mine) < (mycar and 2.7 or 2.2) then goal = math.min(goal, stop_for(gap - (mycar and 10 or 7.5), mycar and pl.along and math.max(pl.along * o.dir, 0) or 0)) end
    for _, q in ipairs(list) do
        if q ~= o and q.car and q.road ~= o.road then -- crossing roads: the one further down the list lets the other through
            local dx, dy = (q.x or 1e9) - (o.x or 0), (q.y or 1e9) - (o.y or 0)
            local d2 = dx * dx + dy * dy
            if d2 < 14400 and o.head_x and q.head_x then
                local front, off = dx * o.head_x + dy * o.head_y, math.abs(dx * o.head_y - dy * o.head_x)
                local same = o.head_x * q.head_x + o.head_y * q.head_y
                if same > 0.8 then -- the same way on another line (before or after a merge)
                    if front > 0 and off < 2.2 then goal = math.min(goal, stop_for(front - 9, q.speed)) end
                elseif same > -0.8 and d2 < 900 then
                    if front > 0.5 * math.sqrt(d2) and o.road > q.road and (q.speed or 0) > 1 then
                        goal = math.min(goal, stop_for(math.sqrt(d2) - 12))
                    elseif d2 < 225 and front > 0.8 * math.sqrt(d2) then
                        goal = math.min(goal, stop_for(math.sqrt(d2) - 8.5))
                    end
                end
            end
        elseif q.road ~= o.road then
            -- people of another road do not count
        elseif q ~= o and q.car and q.dir == o.dir and q.s then
            local g = (q.s - o.s) * o.dir
            if g > 0 and g < far and math.abs((q.lat or place(q.s, q.dir, q.lane)) - (o.lat or mine)) < 2.4 then goal = math.min(goal, stop_for(g - 8.5, q.speed)) end
        elseif q ~= o and q.pass and q.dir ~= o.dir then -- somebody comes round on this side: let them
            local g = (q.s - o.s) * o.dir
            if g > 0 and g < 60 then goal = math.min(goal, stop_for(g - 16)) end
        end
    end
    return goal
end
local function glide(o, px, py, dt) -- far away: along the road without physics
    if not o.glide then
        o.glide, o.parked, o.pass, o.lat = true, false, nil, nil
        o.s = nearest(o.x, o.y, o.s)
        call("ENTITY::SET_ENTITY_COLLISION", "h,b,b->", o.car, false, true)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", o.car, true)
    end
    local goal = clear_ahead(o)
    o.speed = math.clamp(goal, (o.speed or goal) - 6 * dt, (o.speed or goal) + PULL * dt)
    o.s += o.dir * o.speed * dt
    local side = place(o.s, o.dir, o.lane)
    local x, y, _, h = on_road(o.s, o.dir, side)
    local z = ground(o.s, o.dir, side)
    o.head, o.x, o.y, o.since = h, x, y, now()
    o.head_x, o.head_y = -math.sin(h), math.cos(h)
    local up = o.car_model and ride[o.car_model] or 0.6
    move(o.car, x, y, z + up)
    call("ENTITY::SET_ENTITY_ROTATION", "h,v3,i32,b->", o.car, math.atan2(ground(o.s + o.dir * 2, o.dir, side) - ground(o.s - o.dir * 2, o.dir, side), 4), 0.0, h, 2, true)
    hand_over(o)
    if (x - px) ^ 2 + (y - py) ^ 2 < GLIDE_IN ^ 2 then -- near enough: real physics from here
        o.glide, o.held, o.bend = false, false, nil
        call("ENTITY::SET_ENTITY_COLLISION", "h,b,b->", o.car, true, true)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", o.car, false)
        call("PHYSICS::ACTIVATE_PHYSICS", "h->", o.car)
        call("VEHICLE::SET_VEHICLE_FORWARD_SPEED", "h,f32,b->", o.car, o.speed, false)
    end
end

local function steer(o, px, py, dt)
    local x, y, cz = pos(o.car)
    if not x then return end
    if (x - px) ^ 2 + (y - py) ^ 2 > GLIDE_OUT ^ 2 then o.x, o.y = x, y return glide(o, px, py, 0) end
    o.s, o.x, o.y = nearest(x, y, o.s), x, y
    hand_over(o)
    road_of(o)
    local s = o.s
    local mine = place(s, o.dir, o.lane)
    local ok, h = call("ENTITY::GET_ENTITY_HEADING", "h->f32", o.car)
    local ok2, vx, vy, vz = call("ENTITY::GET_ENTITY_VELOCITY", "h,i32->v3", o.car, -1)
    if not ok or not ok2 then return end
    local fx, fy = -math.sin(h), math.cos(h)
    o.head_x, o.head_y = fx, fy
    local along, across = vx * fx + vy * fy, vx * -fy + vy * fx -- forwards, to the left
    o.speed = o.speed or along
    -- Hit, pushed or blocked: the game's own physics has it for a moment. Without this the script would shove whatever is there.
    local hit = o.held and (o.speed - along > 2.5 or math.abs(across - (o.slide or 0)) > 1.6)
    if o.car == mytry then hit, o.loose = false, nil end
    if hit then
        made.hits = (made.hits or 0) + 1
        o.loose = now() + 1.0
    end
    if o.loose then
        o.held = false
        if now() < o.loose then return end
        o.loose, o.speed = nil, math.max(along, 0)
    end
    local goal = clear_ahead(o)
    -- stopped with the player on foot beside it: it waits, so that they can reach the door
    if o.speed < 3 and not mycar and (x - px) ^ 2 + (y - py) ^ 2 < 36 then goal = 0 end
    o.look = (o.look or 0) + 1
    if o.look % 16 == 0 then -- any other vehicle ahead, also one that was left on the road
        o.wall = false
        for _, d in ipairs({ 9.0, 14.0 }) do
            local wx, wy, wz = on_road(s + o.dir * d, o.dir, o.pass and beside(o, s) or mine)
            local v = closest_car(wx, wy, wz, 3.0)
            if v and v ~= o.car then
                local mine = false
                for _, q in ipairs(list) do if q.car == v then mine = true end end
                if not mine then o.wall = true end
            end
        end
    end
    if o.wall or o.car == mytry then goal = 0 end
    -- A car left on the road, or the player standing still in theirs: wait a moment, then go round if nothing comes.
    local ahead_pl = (pl.s - s) * o.dir
    local block = o.wall or mycar and pl.slow and ahead_pl > 0 and ahead_pl < 16 and math.abs(pl.right * o.dir - mine) < 2.9
    if o.pass then
        local gone = (s - o.pass) * o.dir
        if gone > 18 and o.look % 8 == 0 then
            local clear = true
            for _, d in ipairs({ -6.0, 0.0, 6.0 }) do
                local wx, wy, wz = on_road(s + o.dir * d, o.dir, mine)
                local v = closest_car(wx, wy, wz, 2.6)
                if v and v ~= o.car then clear = false end
            end
            if clear or gone > 70 then o.pass = nil end
        end
    elseif block and o.speed < 0.5 and o.car ~= mytry then
        o.wait = o.wait or now()
        if now() - o.wait > 2 and o.look % 8 == 0 then
            local clear = math.abs(pl.right * o.dir - beside(o, s)) > 2.9 or ahead_pl < -8 or ahead_pl > 45
            for _, q in ipairs(list) do
                if q ~= o and q.car and q.s and q.road == o.road then
                    local g = (q.s - s) * o.dir
                    if q.dir ~= o.dir and g > -10 and g < 75 or q.pass and math.abs(g) < 60 then clear = false end
                end
            end
            for _, d in ipairs({ 6.0, 12.0, 18.0 }) do
                local wx, wy, wz = on_road(s + o.dir * d, o.dir, beside(o, s))
                if closest_car(wx, wy, wz, 2.4) then clear = false end
            end
            if clear then
                made.passes = (made.passes or 0) + 1
                o.pass, o.wall, o.wait, goal = s, false, nil, 3
            end
        end
    else
        o.wait = nil
    end
    local lat = o.pass and beside(o, s) or mine
    o.lat = (o.lat or mine) + math.clamp(lat - (o.lat or mine), -3 * dt, 3 * dt)
    o.speed = math.clamp(goal, o.speed - 6 * dt, o.speed + PULL * dt)
    -- Standing: held fast, so that it neither creeps nor shakes and the player can get in (the game's own drivers
    -- roll backwards here, brakes or not). With the player driving close by it stays loose: a crash must be a crash.
    local still = goal < (o.parked and 1.5 or 0.3) and o.speed < (o.parked and 1.5 or 0.4) and not (mycar and (x - px) ^ 2 + (y - py) ^ 2 < 625)
    if still ~= (o.parked or false) then
        o.parked = still
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", o.car, still)
        if not still then call("PHYSICS::ACTIVATE_PHYSICS", "h->", o.car) end
    end
    if still then
        o.speed, o.held, o.bend = 0, false, nil
    else
        -- like a driver: aim at a point of the lane a little ahead and turn no more than the wheels can
        local ahead = math.clamp(o.speed * 0.6, 5, 18)
        local tx, ty = on_road(s + o.dir * ahead, o.dir, o.lat)
        local a = wrap(math.atan2(-(tx - x), ty - y) - h)
        local bend = math.clamp(2 * math.sin(math.clamp(a, -1.2, 1.2)) / ahead, -0.17, 0.17) -- 1 / radius, at least 6 m
        o.bend = (o.bend or bend) + math.clamp(bend - (o.bend or bend), -0.35 * dt, 0.35 * dt) -- hands take time to turn the wheel
        local spin = o.speed * o.bend
        o.slide = spin * AXLE -- a car turns about its back wheels, so its middle also moves sideways
        call("ENTITY::SET_ENTITY_ANGULAR_VELOCITY", "h,v3->", o.car, 0.0, 0.0, spin)
        call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", o.car, fx * o.speed - fy * o.slide, fy * o.speed + fx * o.slide, vz)
        -- The front wheels: the game turns them as far as they go even in a gentle bend, which looks like a drift.
        -- Read where they stand (1 = as far as they go) and correct until they fit the bend.
        local okw, w = call("VEHICLE::_GET_VEHICLE_STEERING_ANGLE", "h->f32", o.car)
        if okw and type(w) == "number" then
            o.bias = math.clamp((o.bias or 0) + (math.atan(o.bend * 2.9) / 0.6 - w) * 4 * dt, -1, 1)
            call("VEHICLE::SET_VEHICLE_STEER_BIAS", "h,f32->", o.car, o.bias)
        end
        o.held = true
    end
    if o.speed > 8 and not o.pass and tick - o.born > 200 then
        local up = cz - ground(s, o.dir, mine)
        if o.car_model and up > 0.2 and up < 1.5 then ride[o.car_model] = (ride[o.car_model] or up) * 0.98 + up * 0.02 end
    end
    -- stuck for good (pushed off, upside down, in a jam): taken away, sooner when nobody is near
    if (x - (o.px or x + 99)) ^ 2 + (y - (o.py or y)) ^ 2 > 9 then
        o.px, o.py, o.since = x, y, now()
    elseif now() - o.since > ((x - px) ^ 2 + (y - py) ^ 2 > 3600 and 10 or 20) and (x - px) ^ 2 + (y - py) ^ 2 > 400 then
        o.stuck = true
    end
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

-- Within about 3 m of sea level the game takes a walker for a swimmer and pulls them down to the water, through the ground.
-- Holding the height on every tick keeps them walking.
local function afloat(o)
    local x, y, z = pos(o.ped)
    if not x or dead(o.ped) then return end
    road_of(o)
    local s, off = nearest(x, y, o.at_s)
    if off > 12 then return end
    o.at_s = s
    local want = ground(s, o.dir, place(s, o.dir, o.lane)) + TALL
    if z < want - 0.05 then
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", o.ped, x, y, want, true, false, false, 0.0)
        made.held = (made.held or 0) + 1
    end
end

local function afloat_free(f) -- the same for a driver who was pulled out, as long as they are on the road
    local x, y, z = pos(f.h)
    if not x or z > 6 or dead(f.h) then return end
    local ok, swims = call("PED::IS_PED_SWIMMING", "h->b", f.h)
    if not (ok and swims == true) and not f.at_s then return end
    pick(f.road)
    local s, off, right = nearest(x, y, f.at_s)
    if off > 9 then f.at_s = nil return end
    f.at_s = s
    local want = ground(s, 1, right) + TALL
    if z < want - 0.05 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", f.h, x, y, want, true, false, false, 0.0) end
end

-- all roads at once take longer than a script may run in one go: each tick prepares half a road
local prepared = 0
vise.on_tick(function()
    tick += 1
    if prepared < 2 * #ROADS then
        prepared += 1
        if prepared % 2 == 1 then read_road(prepared // 2 + 1) else speed_road(prepared // 2) end
        return
    end
    if vise.input.just_pressed("F12") then
        on = not on
        log(on and "on" or "off")
    end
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
    local t = now()
    local dt = math.clamp(t - (last_t or t), 0, 0.1)
    last_t = t
    local moved = lastx and dt > 0 and math.sqrt((px - lastx) ^ 2 + (py - lasty) ^ 2) / dt or 0
    lastx, lasty = px, py
    speed_now = speed_now * 0.9 + moved * 0.1
    local wanted = {}
    for _, o in ipairs(list) do if o.car then wanted[o.road] = true end end
    for k in pairs(wanted) do
        pick(k)
        local s, _, right = nearest(px, py)
        local old = pls[k]
        local along = old and dt > 0 and math.clamp((s - old.s) / dt, -60, 60) or 0
        pls[k] = { s = s, right = right, slow = speed_now < 0.7, along = (old and old.along or along) * 0.9 + along * 0.1 }
    end
    for i = #list, 1, -1 do
        local o = list[i]
        if o.car then
            road_of(o)
            if o.car == mycar then -- theirs now; while they are still at the door it is held, or its driver would drive off
                made.taken = (made.taken or 0) + 1
                log("the player takes a car at %.0f %.0f", px, py)
                table.remove(list, i)
                let_go(o.car, true)
                let_go(o.ped, false, o.road)
            elseif o.glide then
                glide(o, px, py, dt)
            else
                steer(o, px, py, dt)
            end
        elseif o.road and (o.z < 6 or o.at_s) then
            afloat(o)
        end
    end
    for _, f in ipairs(free) do if f.road and exists(f.h) then afloat_free(f) end end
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
    local here = on and px > 1350 and px < 5200 and py > 3250 and py < 7700 and pz > -3
    if here and not busy and tick % (many == FAST_CARS and 10 or 30) == 0 then
        for _ = 1, many == FAST_CARS and 4 or 1 do -- a highway empties fast: several places are tried
            if not busy then begin(px, py) end
        end
    end
    -- one of them per pass
    local n = #list
    if n > 0 then
        local i = (tick // 5) % n + 1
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
            if keep and tick - (o.told or -999) > 90 then
                o.told = tick
                show(o.ped)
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
        for _, o in ipairs(list) do if o.x then
            road_of(o)
            local _, _, z = pos(o.car or o.ped)
            local rz = ground((nearest(o.x, o.y)), o.dir, place((nearest(o.x, o.y)), o.dir, o.lane))
            local along, _, right = nearest(o.x, o.y)
            local _, speed = call("ENTITY::GET_ENTITY_SPEED", "h->f32", o.car or o.ped)
            -- place, height above the ground, speed in m/s, metres beside its lane
            table.insert(t, string.format("%s %.0f %.0f %+.1f v%.0f lane%s %+.1f", o.kind, o.x, o.y, (z or 0) - rz, tonumber(speed) or -1, tostring(o.lane), right * o.dir - place(along, o.dir, o.lane)))
        end end
        log("cars %d people %d made %d/%d removed %d failed %d noseat %d stuck %d orphans %d trash %d woken %d hidden %d taken %d hits %d passes %d free %d depot %d again %d: %s", count("car"), count("walk"), made.cars, made.people, made.removed, made.failed,
            made.noseat, made.stuck, made.orphans, #trash, made.woken or 0, made.hidden or 0, made.taken or 0, made.hits or 0, made.passes or 0, #free, #pool, used, "")
        for i = 1, #t, 4 do log("  %s", table.concat(t, ", ", i, math.min(i + 3, #t))) end -- VISE cuts long lines
    end
end)

vise.on_unload(function()
    for _, o in ipairs(list) do remove(o) end
    for _, f in ipairs(free) do if not f.car then drop(f.h, false) end end
    if busy then remove(busy) end
end)
