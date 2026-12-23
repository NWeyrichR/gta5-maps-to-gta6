-- The game's own road network on our map: is it in, does traffic drive on it, do the police come, do scenario points fill with people
local t, wanted, points = 0, false, nil
local function say(s, ...) vise.log("roads_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local me = function() return call("PLAYER::PLAYER_PED_ID", "->h") end
local FLAGS = { "prop_am_flag_nation_us_01a", "prop_am_flag_leonida_state_seal_01a", "prop_am_flag_vice_dale_county_01a" }
local PLACES = { { 4262, 3816, 3 }, { 4372, 3942, 4 }, { 1974, 6187, 31 }, { 3600, 4400, 10 }, { 4800, 5000, 12 } }
local SCENES = { "stand_smoke", "stand_cellphone", "sit_ground", "lean_wall_back", "stand_generic", "stand_armscrossed", "WORLD_HUMAN_SMOKING" }
local function joaat(s) local h = 0 for i = 1, #s do h = bit32.band(h + string.byte(string.lower(s), i), 0xffffffff) h = bit32.band(h + bit32.lshift(h, 10), 0xffffffff) h = bit32.bxor(h, bit32.rshift(h, 6)) end
    h = bit32.band(h + bit32.lshift(h, 3), 0xffffffff) h = bit32.bxor(h, bit32.rshift(h, 11)) return bit32.band(h + bit32.lshift(h, 15), 0xffffffff) end
local function cars()
    local px, py, pz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me(), true) if not px then return end local p = { x = px, y = py, z = pz }
    local seen, n, moving, kinds = {}, 0, 0, {}
    for a = -5, 5 do for b = -5, 5 do
        local h = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", p.x + a * 36, p.y + b * 36, p.z, 27.0, 0, 70)
        if h and not seen[h] and call("ENTITY::DOES_ENTITY_EXIST", "h->b", h) == true then
            seen[h] = true n += 1
            if (call("ENTITY::GET_ENTITY_SPEED", "h->f32", h) or 0) > 1 then moving += 1 end
            local m = tostring(call("ENTITY::GET_ENTITY_MODEL", "h->u64", h)) kinds[m] = (kinds[m] or 0) + 1
        end
    end end
    local k = {} for m, c in kinds do table.insert(k, m .. "x" .. c) end
    say("t %d at %.0f %.0f %.0f: %d vehicles, %d moving, wanted %s: %s", t, p.x, p.y, p.z, n, moving, tostring(call("PLAYER::GET_PLAYER_WANTED_LEVEL", "h->i32", call("PLAYER::PLAYER_ID", "->h"))), table.concat(k, " "))
end
vise.on_tick(function()
    t += 1
    if t == 5 then for _, m in FLAGS do call("STREAMING::REQUEST_MODEL", "u64->", vise.mm3_64(m)) end end
    if t == 90 then
        for _, q in PLACES do
            local pos, head = buffer.create(32), buffer.create(16)
            local ok = call("PATH::GET_CLOSEST_VEHICLE_NODE_WITH_HEADING", "v3,buf,buf,i32->b", q[1], q[2], q[3], pos, head, 1)
            say("node near %d %d: %s at %.1f %.1f %.1f (or %.1f) heading %.2f, on road %s", q[1], q[2], tostring(ok), buffer.readf32(pos, 0), buffer.readf32(pos, 4), buffer.readf32(pos, 8), buffer.readf32(pos, 16), buffer.readf32(head, 0),
                tostring(call("PATH::IS_POINT_ON_ROAD", "v3->b", q[1], q[2], q[3])))
        end
        for n, m in FLAGS do
            local a, b = buffer.create(32), buffer.create(32)
            call("MISC::GET_MODEL_DIMENSIONS", "u64,buf,buf->", vise.mm3_64(m), a, b)
            say("size of %s: %.2f %.2f %.2f / %.2f %.2f %.2f", m, buffer.readf32(a, 0), buffer.readf32(a, 4), buffer.readf32(a, 8), buffer.readf32(b, 0), buffer.readf32(b, 4), buffer.readf32(b, 8))
        end
        points = {}
        for i, s in SCENES do
            local h = call("TASK::CREATE_SCENARIO_POINT_HASH", "h,u32,v3,f32,u64,f32,b->h", string.rep("\0", 16), joaat(s), 4250.0 + 3 * i, 3806.0, 3.2, 0.0, 0, 0.0, false)
            if h then table.insert(points, { s = s, h = h }) call("TASK::_SET_SCENARIO_POINT_PED_SPAWNING", "h,b->", h, true) call("TASK::_SET_SCENARIO_POINT_ACTIVE", "h,b->", h, true) end
        end
    end
    if t % 300 == 0 then
        cars()
        for _, q in points do say("point %s: exists %s, used %s", q.s, tostring(call("TASK::DOES_SCENARIO_POINT_EXIST", "h->b", q.h)), tostring(call("ENTITY::DOES_ENTITY_EXIST", "h->b", call("TASK::_GET_PED_USING_SCENARIO_POINT", "h->h", q.h) or string.rep("\0", 16)))) end
    end
    if false and WANTED ~= false then say("wanted level 3 set") call("PLAYER::SET_PLAYER_WANTED_LEVEL", "h,i32->", call("PLAYER::PLAYER_ID", "->h"), 3) end
end)
