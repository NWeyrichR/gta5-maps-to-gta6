-- VC2VI: GTA VI's animals where GTA V has its own. A few at a time around the player, made out of sight, taken away when far.
-- They keep GTA VI's own behaviour: they graze, wander, run from people or attack by themselves.
local NEAR, CLOSE, FAR, MOST = 150.0, 45.0, 210.0, 12
local MODELS = {
    rabbit = { "crm_rabbit_cottontaileastern_m_00", "crm_rabbit_marsh_m_00" },
    coyote = { "crm_coyote_m_00" },
    panther = { "crm_panther_florida_m_00", "crm_panther_florida_f_00" },
    cow = { "crm_cattle_holstein_f_00" },
    deer = { "crm_deer_whitetailed_f_00", "crm_deer_whitetailed_m_00" },
    gull = { "crb_gull_herringamerican_m_00", "crb_gull_laughing_m_00" },
    rat = { "crm_rat_brown_m_00" },
    pig = { "crm_pig_yorkshireamerican_m_00" },
    cat = { "crm_cat_domestic_m_00", "crm_cat_feral_m_00" },
    hen = { "crb_chicken_leghorn_f_00", "crb_chicken_leghorn_m_00" },
    rottweiler = { "crm_dog_rottweiler_m_00" },
    shepherd = { "crm_dog_shepherdgerman_m_00" },
    retriever = { "crm_dog_retrieverlabrador_m_00" },
    boar = { "crm_boar_wild_m_00", "crm_boar_wild_m_01" },
    crow = { "crb_crow_american_m_00" },
    hawk = { "crb_hawk_tailedredeastern_m_00" },
}
local ROAM = { cow = 15, pig = 8, hen = 6, cat = 15, gull = 10, crow = 10, rottweiler = 12, shepherd = 12, retriever = 12 } -- metres; the others 40
local LIMIT = { cow = 6, deer = 4, hen = 5, pig = 4, gull = 4, rabbit = 3, coyote = 2, panther = 1 } -- at once; the others 2
local POINTS = require("vc2vi_animals_data")
local tick, busy, live, trash, told = 0, nil, {}, {}, {}
local function log(fmt, ...) vise.log("vc2vi animals: " .. string.format(fmt, ...)) end
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local function exists(h)
    local ok, v = call("ENTITY::DOES_ENTITY_EXIST", "h->b", h)
    return ok and v == true
end
local cells = {} -- 200 m squares, so that the search stays small
for i, p in ipairs(POINTS) do
    local k = (p[2] // 200) .. " " .. (p[3] // 200)
    cells[k] = cells[k] or {}
    table.insert(cells[k], i)
end
local function find(x, y, z, model)
    local out = buffer.create(16)
    local ok, found = call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", x, y, z, 3.0, true, true, out, false, false, false, false)
    if not ok or found ~= true then return nil end
    local h = buffer.readstring(out, 0, 16)
    local ok2, m = call("ENTITY::GET_ENTITY_MODEL", "h->u64", h)
    return ok2 and string.lower(tostring(m)) == string.lower(tostring(model)) and h or nil
end
local function make()
    local b = busy
    b.t += 1
    if b.t > 400 then
        log("%s not made (%s)", b.name, b.step)
        b.p.bad = true
        busy = nil
        return
    end
    if b.step == "load" then
        local ok, v = call("STREAMING::HAS_MODEL_LOADED", "u64->b", b.model)
        if ok and v == true then
            local ok2, n = call("VISE::_CREATE_PED", "u64,v3,f32->i32", b.model, b.p[2], b.p[3], b.p[4] + 0.6, math.rad(b.p[5]))
            if ok2 and n == 1 then b.step = "find" end
        elseif b.t % 30 == 1 then call("STREAMING::REQUEST_MODEL", "u64->", b.model) end
        return
    end
    local h = find(b.p[2], b.p[3], b.p[4] + 0.6, b.model)
    if not h then return end
    call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", h, true, true)
    call("ENTITY::SET_ENTITY_VISIBLE", "h,b->", h, true)
    call("FLOCK::_ALLOW_ANIMAL_WILD_BEHAVIOUR", "h,b->", h, true)
    call("TASK::TASK_WANDER_IN_AREA", "h,v3,f32,f32,f32,i32->", h, b.p[2], b.p[3], b.p[4], ROAM[b.p[1]] or 40.0, 3.0, 8.0, 0)
    call("STREAMING::SET_MODEL_AS_NO_LONGER_NEEDED", "u64->", b.model)
    live[b.i] = { h = h, kind = b.p[1] }
    if not told[b.name] then
        told[b.name] = true
        log("%s at %.0f %.0f", b.name, b.p[2], b.p[3])
    end
    busy = nil
end
local function awake(p, hour) -- GTA V's own hours of the point; 0 0 = always
    local a, b = p[6], p[7]
    if a == b then return true end
    if a < b then return hour >= a and hour < b end
    return hour >= a or hour < b
end
vise.on_tick(function()
    tick += 1
    if tick < 900 then return end
    if busy then make() return end
    if tick % 20 ~= 0 then return end
    local ok, me = call("PLAYER::PLAYER_PED_ID", "->h")
    if not ok then return end
    local ok2, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    if not ok2 or x < 1300 or x > 5100 or y < 3300 or y > 7800 then return end
    for i = #trash, 1, -1 do
        local q = trash[i]
        if exists(q.h) then
            call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", q.h, true, true)
            call(q.n % 2 == 0 and "PED::DELETE_PED" or "ENTITY::DELETE_ENTITY", "buf->", buffer.fromstring(q.h))
            q.n += 1
        else table.remove(trash, i) end
    end
    local n, of = 0, {}
    for i, a in pairs(live) do
        local ok3, ax, ay = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", a.h, false)
        if not exists(a.h) then
            live[i] = nil
            POINTS[i].rest = tick + 10800 -- three minutes before another one comes to this place
        elseif not ok3 or (ax - x) ^ 2 + (ay - y) ^ 2 > FAR * FAR then
            table.insert(trash, { h = a.h, n = 0 })
            live[i] = nil
        else
            n += 1
            of[a.kind] = (of[a.kind] or 0) + 1
        end
    end
    if n >= MOST or #trash > 4 then return end
    local ok4, hour = call("CLOCK::GET_CLOCK_HOURS", "->i32")
    local pick = {}
    for cx = (x - NEAR) // 200, (x + NEAR) // 200 do
        for cy = (y - NEAR) // 200, (y + NEAR) // 200 do
            for _, i in ipairs(cells[cx .. " " .. cy] or {}) do
                local p = POINTS[i]
                local d = (p[2] - x) ^ 2 + (p[3] - y) ^ 2
                if not live[i] and not p.bad and (p.rest or 0) < tick and d < NEAR * NEAR and d > CLOSE * CLOSE and (of[p[1]] or 0) < (LIMIT[p[1]] or 2) and awake(p, ok4 and hour or 12) then table.insert(pick, i) end
            end
        end
    end
    if #pick == 0 then return end
    local i = pick[math.random(#pick)]
    local p = POINTS[i]
    local names = MODELS[p[1]]
    local name = names[math.random(#names)]
    busy = { i = i, p = p, t = 0, step = "load", name = name, model = vise.mm3_64(name) }
end)
log("%d places", #POINTS)
