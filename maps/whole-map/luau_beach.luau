-- Los Santos in GTA VI, first area: the beach (Vespucci, Del Perro, Santa Monica). Made from vc2vi_sandy.luau by tools/beach_script.py.
-- Results go to vise.log ("vc2vi:" lines).
local START = { 1200.0, -1410.0, 6.0 } -- Vespucci Beach; GTA V = here - (2400, 150, 0)
local SAMPLE = "vc2vi_sarl_10_m54"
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
local function in_area(x, y) return x > -500 and x < 3000 and y > -2700 and y < 1000 end
-- SOLID GROUND. GTA V's own collision is in the game's list of static collision (plugin vc2vi_map, vc2vi_static.txt), so the game loads and
-- drops it by itself, for the player, people and cars alike. Here we only ask whether it is there yet.
local function solid()
    local e = me_and_car()
    local _, there = call("ENTITY::HAS_COLLISION_LOADED_AROUND_ENTITY", "h->b", select(2, me_and_car()) or e)
    return there == true
end

-- F5 holds morning, dusk or night, then lets the game's own clock run again
local HOURS, hour_i = { 8, 18, 22 }, 0

-- The game shows Leonida from a camera in the air until its start is through (the establishing shot of a respawn). Black until there is ground instead.
local dark = false
local function light() if dark then dark = false call("CAMERA::_REVOKE_SCREEN_FADE_OUT", "i32,i32,i32->", 0, 800, 0) end end
vise.on_unload(light)

vise.on_tick(function()
    tick += 1
    if tick == 1 and TELEPORT_AT_START then
        local _, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me_and_car(), true)
        if not (x and in_area(x, y)) then dark = true call("CAMERA::_INITIATE_SCREEN_FADE_OUT", "i32,i32,i32,i32,i32,b,i32,i32->", 0, 0, 0, 0, 0, false, 0, 0) end
    elseif tick > 4000 then light() end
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
                light()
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
-- One text per square of 100 m; only the squares round the camera are read.
local LAMP_TEXT = {}
--LAMPS--
local LAMP_AT = {}
local function lamps_at(k)
    if LAMP_AT[k] or not LAMP_TEXT[k] then return LAMP_AT[k] or {} end
    local out = {}
    for _, row in ipairs(string.split(LAMP_TEXT[k], ";")) do
        local v = {}
        for i, n in ipairs(string.split(row, ",")) do v[i] = tonumber(n) end
        table.insert(out, v)
    end
    LAMP_AT[k] = out
    return out
end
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
            local a, b = math.floor(x / 100), math.floor(y / 100)
            for k in pairs(LAMP_AT) do -- forget the squares left behind
                local i = math.floor((k + 500) / 1000)
                if math.abs(i - a) > 2 or math.abs(k - i * 1000 - b) > 2 then LAMP_AT[k] = nil end
            end
            for i = a - 1, a + 1 do for j = b - 1, b + 1 do for _, l in ipairs(lamps_at(i * 1000 + j)) do
                -- [9] = indoors, lit day and night; the rest only after dark
                if (dusk > 0 or l[9]) and (l[1] - x) ^ 2 + (l[2] - y) ^ 2 < (l[7] + 40) ^ 2 then table.insert(lit, { l, l[9] ~= nil }) end
            end end end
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
        if x and x > -2500 and x < 5500 and y > -5000 and y < 3000 then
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
