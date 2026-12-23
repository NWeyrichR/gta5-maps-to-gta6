-- VC2VI: police stations. Parked patrol cars and officers with nothing to do in front of them: GTA VI's own cars, people and scenes, made when
-- the player comes near and taken away when far. They are real officers: they react to crimes by themselves.
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local NEAR, FAR = 170.0, 260.0
local SETTLE = 24 -- rounds of 15 ticks in which a new car is put on the ground and painted
local CARS = { -- model, presets (paint and lights); these are the sheriff's ones
    stanier = { "0xBF0A70C52349C98F", { 0x8BDE041C, 0x7F8AE636 } },
    lowline = { "0xE72C86983FEF4C16", { 0xFEB8CA15 } },
}
local STATIONS = {
    { name = "Sandy Shores", x = 4262.0, y = 3827.0,
        cars = { { "stanier", 1, 4264.5, 3825.4, 2.9, 29.3 }, { "lowline", 1, 4268.2, 3827.4, 2.9, 29.3 } }, -- kind, preset, x, y, z, heading in degrees
        people = { -- model, scene, x, y, z, heading; or model, scene, "hood"/"left"/"right", number of the car
            { "s_m_x_lc_policeambient_00", "lean_backonsidepanel", "right", 1 },
            { "s_m_x_lc_policeambient_00", "stand_smoke", 4259.0, 3827.2, 2.9, 200.0 },
            { "s_f_x_lc_policeambient_00", "stand_cellphone", 4271.8, 3832.6, 2.9, 150.0 },
            { "s_m_x_lc_policeambient_00", "stand_armscrossed", 4256.2, 3823.8, 2.9, 300.0 },
            { "s_f_x_lc_policeambient_00", "stand_generic", 4257.4, 3824.5, 2.9, 120.0 },
        } },
    { name = "Paleto Bay", x = 1964.0, y = 6177.0,
        cars = { { "lowline", 1, 1962.1, 6178.1, 30.5, 209.0 }, { "stanier", 1, 1965.2, 6180.6, 30.5, 209.0 } },
        people = {
            { "s_m_x_lc_policeambient_00", "lean_backonhood", "hood", 1 },
            { "s_f_x_lc_policeambient_00", "stand_smoke", 1963.6, 6173.4, 30.5, 250.0 },
            { "s_m_x_lc_policeambient_00", "stand_cellphone", 1972.0, 6177.4, 30.5, 60.0 },
            { "s_m_x_lc_policeambient_00", "stand_drink", 1967.2, 6175.6, 30.5, 300.0 },
            { "s_f_x_lc_policeambient_00", "stand_armscrossed", 1968.4, 6176.3, 30.5, 120.0 },
        } },
}
local tick, busy = 0, nil
local function log(fmt, ...) vise.log("vc2vi police: " .. string.format(fmt, ...)) end
local function joaat(s)
    local h = 0
    for i = 1, #s do
        h = bit32.band(h + string.byte(s, i), 0xFFFFFFFF)
        h = bit32.band(h + bit32.lshift(h, 10), 0xFFFFFFFF)
        h = bit32.bxor(h, bit32.rshift(h, 6))
    end
    h = bit32.band(h + bit32.lshift(h, 3), 0xFFFFFFFF)
    h = bit32.bxor(h, bit32.rshift(h, 11))
    return bit32.band(h + bit32.lshift(h, 15), 0xFFFFFFFF)
end
local function exists(h)
    local ok, v = call("ENTITY::DOES_ENTITY_EXIST", "h->b", h)
    return ok and v == true
end
local function own(h)
    call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", h, true, true)
    call("ENTITY::SET_ENTITY_VISIBLE", "h,b->", h, true)
    call("ENTITY::SET_ENTITY_ALPHA", "h,i32,b->", h, 255, false)
end
local function loaded(h)
    local ok, v = call("STREAMING::HAS_MODEL_LOADED", "u64->b", h)
    if ok and v == true then return true end
    if busy.t % 30 == 1 then call("STREAMING::REQUEST_MODEL", "u64->", h) end
    return false
end
local function find_car(x, y, z, model)
    local ok, v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", x, y, z, 2.5, model, 70)
    return ok and type(v) == "string" and exists(v) and v or nil
end
local function find_ped(x, y, z, model)
    local out = buffer.create(16)
    local ok, found = call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", x, y, z, 1.2, true, true, out, false, false, false, false)
    if not ok or found ~= true then return nil end
    local h = buffer.readstring(out, 0, 16)
    local ok2, m = call("ENTITY::GET_ENTITY_MODEL", "h->u64", h)
    return ok2 and string.lower(tostring(m)) == string.lower(tostring(model)) and h or nil
end
local function scene(p, name) call("TASK::TASK_START_SCENARIO_IN_PLACE_HASH", "h,u32,i32,b,u32,f32,b->", p, joaat(name), -1, true, 0, 0.0, false) end
local function place(s, q) -- where someone stands: a point of the map, or beside a car
    if type(q[3]) == "number" then return q[3], q[4], q[5], q[6] end
    local c = s.cars[q[4]]
    local a = math.rad(c[6])
    local fx, fy = -math.sin(a), math.cos(a)
    if q[3] == "hood" then return c[3] + fx * 2.75, c[4] + fy * 2.75, c[5], c[6] end
    local k = q[3] == "right" and 1 or -1
    return c[3] + fy * k * 1.35 + fx * 0.6, c[4] - fx * k * 1.35 + fy * 0.6, c[5], c[6] - 90 * k
end
local trash = {} -- the game often ignores the first delete: keep asking until the handle is gone
local function clear(s, me)
    for _, h in pairs(s.officers) do table.insert(trash, { h = h, how = "PED::DELETE_PED", n = 0 }) end
    local ok, mine = call("PED::GET_VEHICLE_PED_IS_USING", "h->h", me)
    for i, h in pairs(s.parked) do -- the game never deletes cars: they wait here, frozen, and are used again
        if ok and h == mine then s.parked[i] = nil else call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", h, true) end
    end
    s.officers, s.on, s.next, s.settle = {}, false, 1, nil
end
local function empty_trash()
    if #trash == 0 then return end
    for i = #trash, 1, -1 do
        local q = trash[i]
        if exists(q.h) then
            call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", q.h, false)
            call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", q.h, true, true)
            call(q.n % 2 == 0 and q.how or "ENTITY::DELETE_ENTITY", "buf->", buffer.fromstring(q.h))
            q.n += 1
        end
        if not exists(q.h) then table.remove(trash, i) end
    end
    if #trash == 0 then log("everything taken away is gone") end
end
for _, s in ipairs(STATIONS) do s.officers, s.parked, s.on, s.next = {}, {}, false, 1 end

local function make(s) -- one car or person at a time
    local b = busy
    b.t += 1
    if b.t > 600 then log("%s: number %d not made (%s)", s.name, b.i, b.step) s.next += 1 busy = nil return end
    if b.car then
        local c = b.car
        if b.step == "load" then
            if loaded(b.model) and select(2, call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", b.model, c[3], c[4], c[5] + 0.5, math.rad(c[6]))) == 1 then b.step = "find" end
        else
            local v = find_car(c[3], c[4], c[5], b.model)
            if v then
                own(v)
                call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", v, true)
                call("VEHICLE::_APPLY_VEHICLE_PRESET_BY_HASH", "h,u32->", v, CARS[c[1]][2][c[2]])
                s.parked[b.i] = v
                s.settle = SETTLE
                s.next += 1
                busy = nil
            end
        end
    elseif b.step == "load" then
        if loaded(b.model) and select(2, call("VISE::_CREATE_PED", "u64,v3,f32->i32", b.model, b.x, b.y, b.z + 1.0, math.rad(b.h))) == 1 then b.step = "find" end
    else
        local p = find_ped(b.x, b.y, b.z + 1.0, b.model)
        if p then
            own(p)
            call("ENTITY::SET_ENTITY_HEADING", "h,f32->", p, math.rad(b.h))
            scene(p, b.q[2])
            s.officers[b.i - #s.cars] = p
            s.next += 1
            busy = nil
        end
    end
end
local function begin(s)
    local i = s.next
    if i <= #s.cars then
        local c = s.cars[i]
        local old = s.parked[i]
        if not (old and exists(old)) then old = find_car(c[3], c[4], c[5], CARS[c[1]][1]) end
        if old then
            s.parked[i], s.settle, s.next = old, SETTLE, i + 1
            call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", old, true)
        else
            busy = { s = s, i = i, t = 0, step = "load", car = c, model = CARS[c[1]][1] }
        end
    elseif i <= #s.cars + #s.people then
        local q = s.people[i - #s.cars]
        local x, y, z, h = place(s, q)
        busy = { s = s, i = i, t = 0, step = "load", q = q, x = x, y = y, z = z, h = h, model = vise.mm3_64(q[1]) }
    elseif not s.told then
        s.told = true
        log("%s: %d cars and %d officers", s.name, #s.parked, #s.officers)
    end
end

vise.on_tick(function()
    tick += 1
    if tick < 700 then return end
    if busy then make(busy.s) return end
    if tick % 15 ~= 0 then return end
    local ok, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if not ok then return end
    local ok2, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    if not ok2 then return end
    empty_trash()
    for _, s in ipairs(STATIONS) do
        if s.on and (s.x - x) ^ 2 + (s.y - y) ^ 2 > FAR * FAR then
            clear(s, me)
            s.told = false
        end
    end
    for _, s in ipairs(STATIONS) do
        local d = math.sqrt((s.x - x) ^ 2 + (s.y - y) ^ 2)
        if d < NEAR and #trash == 0 then
            s.on = true
            if d < 110 then -- a car that fell through ground that was not there yet comes back
                for i, v in pairs(s.parked) do
                    local ok3, vx, vy, vz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", v, true)
                    if ok3 and vz < s.cars[i][5] - 2 then
                        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", v, true)
                        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", v, s.cars[i][3], s.cars[i][4], s.cars[i][5] + 1.0, false, false, false, 0.0)
                        s.settle = SETTLE
                    end
                end
            end
            if s.settle and d < 110 then
                for i, v in pairs(s.parked) do
                    local c = s.cars[i]
                    local ok3, there = call("ENTITY::HAS_COLLISION_LOADED_AROUND_ENTITY", "h->b", v)
                    if s.settle == SETTLE and not (ok3 and there == true) then break end -- no ground yet: the cars stay frozen
                    if s.settle % 4 == 0 then call("VEHICLE::_APPLY_VEHICLE_PRESET_BY_HASH", "h,u32->", v, CARS[c[1]][2][c[2]]) end -- the first one is lost while the car still loads
                    if s.settle == SETTLE then
                        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", v, false)
                        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", v, c[3], c[4], c[5] + 1.0, false, false, false, 0.0)
                        call("ENTITY::SET_ENTITY_HEADING", "h,f32->", v, math.rad(c[6]))
                    end
                    if s.settle > SETTLE - 6 then
                        call("PHYSICS::ACTIVATE_PHYSICS", "h->", v)
                        call("VEHICLE::SET_VEHICLE_ON_GROUND_PROPERLY", "h,b,i32,b->b", v, false, 0, false)
                    end
                    if i == #s.parked then s.settle = s.settle > 1 and s.settle - 1 or nil end
                end
            end
            begin(s)
            if busy then return end
            if tick % 300 == 0 then -- back to the scene after a disturbance, when nothing is going on any more
                for i, p in pairs(s.officers) do
                    local q = s.people[i]
                    if exists(p) and select(2, call("PED::IS_PED_ACTIVE_IN_SCENARIO", "h,i32->b", p, 0)) == false and select(2, call("PED::IS_PED_IN_COMBAT", "h,h->b", p, me)) ~= true then
                        local px, py = select(2, call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", p, true))
                        local wx, wy = place(s, q)
                        if type(px) == "number" and (px - wx) ^ 2 + (py - wy) ^ 2 < 4 and select(2, call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", p, true)) ~= true then scene(p, q[2]) end
                    end
                end
            end
        end
    end
end)
