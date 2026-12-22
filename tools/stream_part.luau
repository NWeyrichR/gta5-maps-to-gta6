-- STREAMING. Full tiles near the player (NEAR/FAR), the simple version of every tile (farl, solid) and the surroundings (faro) for good.
-- Several models are requested at once, ranked by where the player will be in the next seconds. An object is pinned the tick it
-- exists (it is born loose and falls), stays hidden until its whole tile is there, then the two versions swap in one go.
local MAX_LOAD, MAX_WAIT, CREATE_GAP = 4, 6, 3
local BIRTH = 200.0 -- objects are born this far below, out of sight, then put in place
local pieces, groups = {}, {}
local function group_of(key)
    if not groups[key] then groups[key] = { parts = {}, far = {}, full = false } end
    return groups[key]
end
for _, t in ipairs(TILES) do
    local g = group_of(string.match(t[1], "^vc2vi_ny_%d+_m%d+"))
    local p = { name = t[1], x = t[2], y = t[3], hd = true, g = g }
    table.insert(pieces, p); table.insert(g.parts, p)
end
for _, t in ipairs(FARS) do
    local p = { name = t[1], x = t[2], y = t[3], hd = false }
    if t[4] ~= "" then p.g = group_of(t[4]); p.simple = true; table.insert(p.g.far, p) end
    table.insert(pieces, p)
end
local loading, waiting = {}, {}
local stk, gap = 0, 0
local me_x, me_y, vel_x, vel_y = nil, nil, 0, 0
local stat = { made = 0, max_drop = 0, max_wait = 0, bare = 0 }

local function show(p, on)
    if p.h and p.shown ~= on then
        p.shown = on
        call("ENTITY::SET_ENTITY_VISIBLE", "h,b->", p.h, on)
    end
end
local function all_up(list)
    for _, p in ipairs(list) do if not p.h then return false end end
    return #list > 0
end
local function settle(g) -- which version of a tile is seen
    local full, far = all_up(g.parts) and not g.leaving, all_up(g.far)
    if full and not g.full then
        g.full, g.swap = true, stk + 8 -- both for a moment, so there is never a hole
        for _, p in ipairs(g.parts) do show(p, true) end
    elseif not full then
        g.full, g.swap = false, nil
        for _, p in ipairs(g.far) do show(p, true) end
        if not g.leaving then for _, p in ipairs(g.parts) do show(p, not far) end end
    end
end
local function drop_list(list, p)
    for i, q in ipairs(list) do if q == p then table.remove(list, i) return end end
end
local function pin(p)
    local ok, got = call("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "v3,f32,u64,u64,b->h", p.x, p.y, ISLAND[3] - BIRTH, 900.0, vise.mm3_64(p.name), 0, false)
    if not ok or type(got) ~= "string" then return false end
    local _, ex = call("ENTITY::DOES_ENTITY_EXIST", "h->b", got)
    if not ex then return false end
    local _, _, _, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", got, true)
    call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", got, true)
    call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", got, p.x, p.y, ISLAND[3], false, false, false, 0.0)
    call("ENTITY::SET_ENTITY_ROTATION", "h,v3,i32,b->", got, 0.0, 0.0, 0.0, 2, true)
    p.h, p.shown, p.state = got, true, "up"
    stat.made += 1
    if z then stat.max_drop = math.max(stat.max_drop, ISLAND[3] - BIRTH - z) end
    stat.max_wait = math.max(stat.max_wait, stk - p.at)
    if p.g then settle(p.g) end
    return true
end
local function rank(p) -- smaller is sooner; nil = not wanted now
    local d = math.huge
    for _, s in ipairs({ 0, 2, 4, 7 }) do
        d = math.min(d, (p.x - me_x - vel_x * s) ^ 2 + (p.y - me_y - vel_y * s) ^ 2)
    end
    if p.simple then return d end
    if p.hd then
        if d > NEAR * NEAR then return nil end
        return (d < 150 * 150 and 0 or 1e8) + d
    end
    return 1e9 + d
end
local function ground_up(x, y, r) -- is every solid simple tile within r metres there?
    for _, p in ipairs(pieces) do
        if p.simple and not p.h and math.abs(p.x - x) < r and math.abs(p.y - y) < r then return false end
    end
    return true
end

vise.on_tick(function()
    if tile_i == 0 then return end
    stk += 1
    gap -= 1
    for i = #waiting, 1, -1 do
        local p = waiting[i]
        if pin(p) then
            table.remove(waiting, i)
        elseif stk - p.at > 600 then
            p.lost = (p.lost or 0) + 1
            log("%s: object not found (%d)", p.name, p.lost)
            table.remove(waiting, i)
            if p.lost < 3 then p.state, p.not_before = nil, stk + 1200 else p.state = "gone" end
        end
    end
    for i = #loading, 1, -1 do
        local p = loading[i]
        local _, ok = call("STREAMING::HAS_MODEL_LOADED", "u64->b", vise.mm3_64(p.name))
        if ok then
            if gap <= 0 and #waiting < MAX_WAIT then
                table.remove(loading, i)
                call("VISE::_CREATE_OBJECT", "u64,v3,b->i32", vise.mm3_64(p.name), p.x, p.y, ISLAND[3] - BIRTH, false)
                p.state, p.at, gap = "made", stk, CREATE_GAP
                table.insert(waiting, p)
            end
        elseif (stk - p.at) % 30 == 29 then
            call("STREAMING::REQUEST_MODEL", "u64->", vise.mm3_64(p.name))
            if stk - p.at > 900 then
                log("%s: not loaded, again later", p.name)
                table.remove(loading, i)
                p.state, p.not_before = nil, stk + 1200
            end
        end
    end
    if stk % 6 == 1 then
        local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
        local _, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        if not x then return end
        if me_x and (x - me_x) ^ 2 + (y - me_y) ^ 2 < 400 then -- metres per second at 60 ticks; a teleport does not count
            vel_x += ((x - me_x) * 10 - vel_x) * 0.3
            vel_y += ((y - me_y) * 10 - vel_y) * 0.3
        else
            vel_x, vel_y = 0, 0
        end
        me_x, me_y = x, y
        if not ground_up(x, y, 100) then stat.bare += 1 end
        while #loading < MAX_LOAD do
            local best, bd = nil, math.huge
            for _, p in ipairs(pieces) do
                if not p.state and not (p.g and p.hd and p.g.leaving) and stk >= (p.not_before or 0) then
                    local d = rank(p)
                    if d and d < bd then best, bd = p, d end
                end
            end
            if not best then break end
            best.state, best.at = "load", stk
            call("STREAMING::REQUEST_MODEL", "u64->", vise.mm3_64(best.name))
            table.insert(loading, best)
        end
    end
    if stk % 4 == 0 and me_x then
        for _, g in pairs(groups) do
            if g.swap and stk >= g.swap then
                g.swap = nil
                for _, p in ipairs(g.far) do show(p, false) end
            end
            local a = g.parts[1]
            if a and not g.leaving and (a.x - me_x) ^ 2 + (a.y - me_y) ^ 2 > FAR * FAR and (a.x - me_x - vel_x * 7) ^ 2 + (a.y - me_y - vel_y * 7) ^ 2 > FAR * FAR then
                local any = false
                for _, p in ipairs(g.parts) do any = any or p.state == "up" end
                if any and all_up(g.far) then
                    g.leaving = stk + 8 -- the simple version first, then the full one goes
                    settle(g)
                end
            end
            if g.leaving and stk >= g.leaving then
                local left = false
                for _, p in ipairs(g.parts) do
                    if p.h then
                        call("OBJECT::DELETE_OBJECT", "buf->", buffer.fromstring(p.h))
                        call("STREAMING::SET_MODEL_AS_NO_LONGER_NEEDED", "u64->", vise.mm3_64(p.name))
                        p.h, p.state, p.shown = nil, nil, nil
                        left = true
                        break -- one per pass
                    elseif p.state then left = true end
                end
                if not left then g.leaving = nil end
            end
        end
    end
    if not released and stk % 10 == 0 and ground_up(ISLAND[1], ISLAND[2], 350) and all_up(group_of(string.match(AUTO_NAME, "^vc2vi_ny_%d+_m%d+")).parts) then
        released = true
        local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, false)
        log("player released over the centre tile (tick %d)", stk)
    end
    if stk % 300 == 0 then
        local hd, si, ot = 0, 0, 0
        for _, p in ipairs(pieces) do if p.h then if p.hd then hd += 1 elseif p.simple then si += 1 else ot += 1 end end end
        log("stream t%d: full %d simple %d around %d, load %d wait %d, speed %.0f, fell at most %.2f m, longest birth %d ticks, over missing ground %d times",
            stk, hd, si, ot, #loading, #waiting, math.sqrt(vel_x ^ 2 + vel_y ^ 2), stat.max_drop, stat.max_wait, stat.bare)
        stat.max_drop, stat.max_wait, stat.bare = 0, 0, 0
    end
end)

