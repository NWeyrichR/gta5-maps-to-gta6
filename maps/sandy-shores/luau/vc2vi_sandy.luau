-- The north of San Andreas in GTA VI: Sandy Shores, the Alamo Sea, Grapeseed, Mount Chiliad and Paleto Bay.
-- The map itself is three of the game's own map files (tools/gen_map.py): the game streams it, swaps its levels of detail and drops it.
-- The plugin vc2vi_map makes them load by distance. This script brings the player there, and does what a map file cannot: lamps close by, the calm lake, a safety net.
-- Results go to vise.log ("vc2vi:" lines).
local INSIDE = @INSIDE -- the last rows of CLOSE_LAMPS are indoors: lit day and night
local START = { 4371.0, 3944.0, 3.0 } -- the street by the trailer; GTA V = here - (2400, 150, -30)
local SAMPLE = "vc2vi_sarl_24_m28"
local TELEPORT_AT_START = true
local here = false -- the map is on
local tick, foot, held, last = 0, {}, nil, {}
local function log(fmt, ...) vise.log("vc2vi: " .. string.format(fmt, ...)) end
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local function me_and_car()
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    local _, driving = call("PED::IS_PED_IN_ANY_VEHICLE", "h,b,b,b->b", me, false, false, false)
    if driving == true then
        local ok, car = call("PED::GET_VEHICLE_PED_IS_USING", "h,b->h", me, false)
        if ok and type(car) == "string" then return me, car, true end
    end
    return me, me, false
end
local function put(e, x, y, z) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", e, x, y, z, false, false, false, 0.0) end
local function in_area(x, y) return x > 1300 and x < 5600 and y > 3200 and y < 8000 end
-- SOLID GROUND. The game gives the scenery of a map file no physics (its own ground comes from separate collision files), but an object
-- made by a script has it. So close to the player every piece is there twice: the map file's is seen, ours is hidden and carries.
-- Both share one model in memory. Full tiles close by, simple tiles further out for whoever drives fast.
local WANT, DROP = { 120.0, 450.0, 450.0 }, { 220.0, 600.0, 600.0 } -- metres from the edge of the piece: full, simple, surroundings
local BIRTH = 200.0 -- objects are born loose and fall: far below, then they are pinned in place
local pieces, busy = {}, {}
for _, r in ipairs(require("vc2vi_solid")) do table.insert(pieces, { name = r[1], x = r[2], y = r[3], z = r[4], half = r[5], kind = r[6], hash = vise.mm3_64(r[1]) }) end
local function away(p, x, y) return math.sqrt(math.max(math.abs(p.x - x) - p.half, 0) ^ 2 + math.max(math.abs(p.y - y) - p.half, 0) ^ 2) end
local go = 0
local function solid(x, y) -- does the ground under this point carry? The best version of it has to be pinned for a moment first.
    local best, up = 9, false
    for _, p in ipairs(pieces) do
        if away(p, x, y) == 0 and p.kind <= best then
            local ok = p.h ~= nil and go - p.since > 30
            up = ok or (p.kind == best and up)
            best = p.kind
        end
    end
    return up
end
local function let_go(p)
    if p.h then call("OBJECT::DELETE_OBJECT", "buf->", buffer.fromstring(p.h)) end
    call("STREAMING::SET_MODEL_AS_NO_LONGER_NEEDED", "u64->", p.hash)
    p.h, p.state = nil, nil
end
local function pin(p)
    local ok, got = call("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "v3,f32,u64,u64,b->h", p.x, p.y, p.z - BIRTH, 900.0, p.hash, 0, false)
    if not ok or type(got) ~= "string" then return false end
    local _, there = call("ENTITY::DOES_ENTITY_EXIST", "h->b", got)
    if there ~= true then return false end
    call("ENTITY::SET_ENTITY_VISIBLE", "h,b->", got, false)
    call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", got, true)
    call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", got, p.x, p.y, p.z, false, false, false, 0.0)
    call("ENTITY::SET_ENTITY_ROTATION", "h,v3,i32,b->", got, 0.0, 0.0, 0.0, 2, true)
    p.h, p.state, p.since = got, "up", go
    return true
end
local vx, vy, px, py = 0, 0, nil, nil
vise.on_tick(function()
    if not here then return end
    go += 1
    for i = #busy, 1, -1 do
        local p = busy[i]
        p.wait += 1
        if p.state == "load" then
            local _, ok = call("STREAMING::HAS_MODEL_LOADED", "u64->b", p.hash)
            if ok == true then
                call("VISE::_CREATE_OBJECT", "u64,v3,b->i32", p.hash, p.x, p.y, p.z - BIRTH, false)
                p.state, p.wait = "made", 0
            elseif p.wait % 60 == 0 then call("STREAMING::REQUEST_MODEL", "u64->", p.hash) end
        elseif pin(p) then table.remove(busy, i)
        elseif p.wait > 300 then
            log("%s: solid piece not found, again", p.name)
            let_go(p)
            table.remove(busy, i)
        end
    end
    if go % 6 ~= 0 then return end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    local _, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    if not x then return end
    if px and (x - px) ^ 2 + (y - py) ^ 2 < 400 then vx += ((x - px) * 10 - vx) * 0.3 vy += ((y - py) * 10 - vy) * 0.3 else vx, vy = 0, 0 end
    px, py = x, y
    local best, rank = nil, math.huge
    for _, p in ipairs(pieces) do
        local d = math.min(away(p, x, y), away(p, x + vx * 2, y + vy * 2), away(p, x + vx * 5, y + vy * 5))
        if p.state == "up" and d > DROP[p.kind] then let_go(p)
        elseif not p.state and d < WANT[p.kind] then
            local r = d + (p.kind == 1 and 60 or 0) -- the light simple tile first
            if r < rank then best, rank = p, r end
        end
    end
    if best and #busy < 6 then
        best.state, best.wait = "load", 0
        call("STREAMING::REQUEST_MODEL", "u64->", best.hash)
        table.insert(busy, best)
    end
end)
vise.on_unload(function() for _, p in ipairs(pieces) do if p.h then let_go(p) end end end)

-- F5 holds morning, dusk or night, then lets the game's own clock run again
local HOURS, hour_i = { 8, 18, 22 }, 0

vise.on_tick(function()
    tick += 1
    if not here then
        if tick < 300 or tick % 30 ~= 0 then return end
        local _, v = call("STREAMING::IS_MODEL_VALID", "u64->b", vise.mm3_64(SAMPLE))
        if v ~= true then return end
        here = true
        log("on at tick %d", tick)
        if TELEPORT_AT_START then
            local me = me_and_car()
            put(me, START[1], START[2], START[3] + 15.0)
            held = { x = START[1], y = START[2], since = tick, start = true }
        end
        return
    end
    local me, e, driving = me_and_car()
    if tick % 6 == 0 then
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", e, true)
        if not x then return end
        -- a jump of more than 60 m into the map: hang in the air until there is ground
        if last.x and not held and in_area(x, y) and (x - last.x) ^ 2 + (y - last.y) ^ 2 > 3600 then held = { x = x, y = y, z = z, since = tick } end
        last.x, last.y = x, y
        if held then
            if held.start and tick - held.since < 1200 and (x - START[1]) ^ 2 + (y - START[2]) ^ 2 > 900 then -- the save put the player back: once more
                put(e, START[1], START[2], START[3] + 15.0)
                last.x, last.y = START[1], START[2]
                return
            end
            local ready = tick - held.since > 60 and solid(x, y) or tick - held.since > (held.start and 9000 or 1800) -- the first tiles come from a slow disk
            call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", e, not ready)
            if ready then
                log("ground at %.0f %.0f: %s after %d ticks", x, y, tostring(solid(x, y)), tick - held.since)
                held = nil
            end
            return
        end
    end
    -- safety net: whoever slips through the ground goes back to where they last stood
    if tick % 15 == 0 and not held then
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", e, true)
        if x and z then
            if foot.z and math.abs(z - foot.z) < (driving and 0.8 or 0.3) and z > 0.5 then
                foot.x, foot.y, foot.safe_z, foot.at = x, y, z, tick
            elseif foot.at and z < -45 and tick - foot.at < 600 and (x - foot.x) ^ 2 + (y - foot.y) ^ 2 < 90000 then
                put(e, foot.x, foot.y, foot.safe_z + 1.5)
                call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", e, 0.0, 0.0, 0.0)
                log("fell through at %.1f %.1f, put back", x, y)
                z = foot.safe_z + 1.5
            end
            foot.z = z
        end
    end
    if vise.input.just_pressed("F5") then
        hour_i = (hour_i + 1) % (#HOURS + 1)
        if hour_i == 0 then call("CLOCK::PAUSE_CLOCK", "b->", false) end
        log("hour %s", tostring(HOURS[hour_i] or "free"))
    end
    if tick % 120 == 1 then
        call("ENTITY::SET_ENTITY_INVINCIBLE", "h,b->", me, true)
        if HOURS[hour_i] then
            call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", HOURS[hour_i], 30, 0, true)
            call("CLOCK::PAUSE_CLOCK", "b->", true)
        end
    end
end)

-- The lamps are in the game's own distant light files (tools/make_lodlights.py). The game leaves one out while the camera is
-- within its range, so just then an ordinary light is drawn here. The table is written by make_lodlights.py.
local CLOSE_LAMPS = {}
--LAMPS--
local NEAR_POWER = 1.0
local eye -- where the camera was in the last tick
local lit, lit_tick, dusk = {}, 0, 0
vise.on_tick(function()
    lit_tick += 1
    if not here then return end
    if lit_tick % 30 == 1 then
        local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
        local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        if not x then return end
        lit = {}
        local _, hour = call("CLOCK::GET_CLOCK_HOURS", "->i32")
        local _, minute = call("CLOCK::GET_CLOCK_MINUTES", "->i32")
        if type(hour) == "number" and type(minute) == "number" then
            local h = hour + minute / 60
            -- 0 by day, 1 at night; they come up from 17:30 to 18:15 and go down from 6:30 to 7:00
            dusk = h > 12 and math.clamp((h - 17.5) / 0.75, 0, 1) or math.clamp((7 - h) / 0.5, 0, 1)
        end
        do
            local ok, cx, cy = call("CAMERA::GET_FINAL_RENDERED_CAM_COORD", "->v3")
            if ok and cx then x, y = cx, cy end
            -- those the camera can reach before the next look: 40 m on top of the range
            for n, l in ipairs(CLOSE_LAMPS) do
                -- the last ones are indoors, lit day and night; the rest only after dark
                if (dusk > 0 or n > #CLOSE_LAMPS - INSIDE) and (l[1] - x) ^ 2 + (l[2] - y) ^ 2 < (l[7] + 40) ^ 2 then table.insert(lit, { l, n > #CLOSE_LAMPS - INSIDE }) end
            end
        end
    end
    do
        if #lit == 0 then eye = nil return end
        local ok, cx, cy, cz = call("CAMERA::GET_FINAL_RENDERED_CAM_COORD", "->v3")
        if not ok or not cx then
            if lit_tick % 600 == 1 then log("near lamps: %s", tostring(cx)) end
            return
        end
        -- the picture shows where the camera will be one tick later; without this step a lamp flashes when its range is crossed
        local px, py, pz = cx, cy, cz
        if eye and (cx - eye[1]) ^ 2 + (cy - eye[2]) ^ 2 + (cz - eye[3]) ^ 2 < 9 then
            cx, cy, cz = 2 * cx - eye[1], 2 * cy - eye[2], 2 * cz - eye[3]
        end
        eye = { px, py, pz }
        for _, q in ipairs(lit) do
            local l = q[1]
            if (l[1] - cx) ^ 2 + (l[2] - cy) ^ 2 + (l[3] - cz) ^ 2 < l[7] ^ 2 then
                call("GRAPHICS::DRAW_LIGHT_WITH_RANGE", "v3,i32,i32,i32,f32,f32->", l[1], l[2], l[3], l[4], l[5], l[6], l[7], l[8] * NEAR_POWER * (q[2] and 1 or dusk))
            end
        end
    end
end)

-- No camera of its own while you stand still, no slow motion when you die, no arrest.
-- The plugin listens to an impossible health value (vc2vi_map, CALM DEATH); it never reaches the game.
local IS_DEAD = 0x5C2B1002
local ON_OUR_MAP = 0x5C2B1001 -- the plugin (ONLY OUR MAP) then loads nothing of Leonida
local quiet = 0
vise.on_tick(function()
    if not here then return end
    quiet += 1
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    local _, idle = call("CAMERA::IS_CINEMATIC_IDLE_CAM_RENDERING", "->b")
    local _, _, driving = me_and_car()
    if not driving then call("CAMERA::_FORCE_CINEMATIC_CAM_RENDERING", "b,b->", false, false) end -- asked for in every frame; a car keeps its cinematic view
    if idle == true then call("CAMERA::_TRIGGER_CINEMATIC_CAM_EXIT", "->") end
    local _, dead = call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true)
    if dead == true then
        call("ENTITY::SET_ENTITY_HEALTH", "h,i32,u64,u64,b,b->", me, IS_DEAD, "0x0", "0x0", false, false)
        call("MISC::SET_TIME_SCALE", "f32->", 1.0)
    elseif quiet % 30 == 0 then
        local _, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        if x and x > -500 and x < 7500 and y > 2500 and y < 10500 then
            call("ENTITY::SET_ENTITY_HEALTH", "h,i32,u64,u64,b,b->", me, ON_OUR_MAP, "0x0", "0x0", false, false)
            call("LAW::_SET_CAN_LAW_ARREST_PED", "h,b->", me, false)
        elseif quiet % 300 == 0 then
            call("LAW::_SET_CAN_LAW_ARREST_PED", "h,b->", me, true)
        end
    end
end)

-- The Alamo Sea is GTA VI's own ocean, whose waves are up to a metre high: near the lake the wind on the water is 0 (2 cm).
local calm, calm_tick = false, 0
vise.on_tick(function()
    calm_tick += 1
    if calm_tick % 30 ~= 0 or not here then return end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    local _, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    if not x then return end
    local lake = x > 1700 and x < 5400 and y > 3000 and y < 5700 -- the sea north of the mountains keeps its waves
    if lake then
        call("WATER::_OVERRIDE_OCEAN_BEAUFORT_SCALE", "i32,b->", 0, true)
    elseif calm then
        call("WATER::_OVERRIDE_OCEAN_BEAUFORT_SCALE", "i32,b->", -1, false)
    end
    calm = lake
end)
vise.on_unload(function() call("WATER::_OVERRIDE_OCEAN_BEAUFORT_SCALE", "i32,b->", -1, false) end)
