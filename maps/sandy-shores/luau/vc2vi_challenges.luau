-- San Andreas Challenges: things to do on the ported map. F6 opens the list, F6 again gives up the running one.
-- Races along GTA V's own roads and trails, a boat race on the Alamo Sea and an endless courier job.
-- Routes: tools/gen_challenges.py. Best times are kept between sessions. Results go to vise.log ("vc2vi challenges:" lines).
local GameUI = require("game_ui")
local Debug = require("debug_draw")
local ROUTES = require("vc2vi_routes")
local KEY = "F6"
local WALLET = 0x96F2DE61

local function log(fmt, ...) vise.log("vc2vi challenges: " .. string.format(fmt, ...)) end
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local function player() local _, me = call("PLAYER::PLAYER_PED_ID", "->h") return me end
local function where(e) local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", e, true) return x, y, z end
local function now() local _, v = call("MISC::GET_GAME_TIMER", "->i32") return v end
local function clock(ms) return string.format("%d:%04.1f", ms // 60000, ms % 60000 / 1000) end

local LAKE = { { 4040, 4250, 0.5 }, { 3760, 4330, 0.5 }, { 3420, 4260, 0.5 }, { 3080, 4300, 0.5 }, { 2800, 4180, 0.5 }, { 2960, 3960, 0.5 }, { 3300, 3990, 0.5 }, { 3640, 4060, 0.5 }, { 4040, 4250, 0.5 } }
-- time = seconds for gold, silver, bronze; models = the first one the game knows is used
local LIST = {
    { id = "downhill", name = "Chiliad Downhill", text = "Mount Chiliad to Paleto Bay on two wheels", route = ROUTES.downhill, radius = 14, time = { 330, 420, 560 }, pay = { 5000, 3000, 1500 }, models = { "sanchez", "bf400", "manchez", "scorcher", "bmx", "dubsta" } },
    { id = "express", name = "Paleto Express", text = "Sandy Shores to Paleto Bay by road", route = ROUTES.express, radius = 18, time = { 210, 260, 340 }, pay = { 4000, 2500, 1200 }, models = { "comet", "banshee", "buffalo", "dominator", "dubsta" } },
    { id = "grapeseed", name = "Grapeseed Run", text = "From the bank in Paleto Bay down to Grapeseed", route = ROUTES.grapeseed, radius = 18, time = { 180, 225, 300 }, pay = { 4000, 2500, 1200 }, models = { "banshee", "comet", "buffalo", "dominator", "dubsta" } },
    { id = "lake", name = "Alamo Sea Regatta", text = "One lap of the lake by boat", route = LAKE, radius = 24, time = { 150, 185, 240 }, pay = { 4000, 2500, 1200 }, models = { "dinghy" }, boat = true },
    -- not ready: TASK_PARACHUTE starts the fall, but the canopy never opens (the player probably needs the item first)
    -- { id = "jump", name = "Chiliad Base Jump", text = "Out of the sky above the summit, land on the target", jump = { 2850, 5870, 1150 }, target = { 2376.0, 6560.0, 31.0 } },
    { id = "courier", name = "Blaine County Courier", text = "Parcel after parcel: every one pays more, the clock gets tighter", courier = true, models = { "buffalo", "dubsta" } },
}
local MEDAL = { "Gold", "Silver", "Bronze" }

local run = nil -- the challenge being played
local hud = nil -- what the overlay shows

local function best(id) local v = vise.storage.get("vc2vi_best_" .. id) return type(v) == "number" and v or nil end
local function pay(n) if n > 0 then call("VISE::_ADD_CASH", "u32,i64->i64", WALLET, n) end end
local function say(title, body, seconds) GameUI.hint(title, body, seconds or 6) end
local function waypoint(p) if p then GameUI.map.destination.set_coords(p) else GameUI.map.destination.clear() end end

local function stop(reason)
    if not run then return end
    log("%s ended: %s", run.def.id, reason)
    waypoint(nil)
    if run.car then
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", run.car, false)
        call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", run.car, false, true) -- the game may take it away later
    end
    call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", player(), false)
    run, hud = nil, nil
end

local function finish(ms)
    local d = run.def
    local medal
    for i, s in ipairs(d.time) do if ms <= s * 1000 then medal = i break end end
    local old = best(d.id)
    local record = not old or ms < old
    if record then vise.storage.set("vc2vi_best_" .. d.id, ms) end
    local money = medal and d.pay[medal] or 500
    pay(money)
    say(d.name, string.format("%s%s   $%d%s", clock(ms), medal and "   " .. MEDAL[medal] or "", money, record and "   New best time" or "   Best " .. clock(old)), 9)
    stop("finished in " .. clock(ms))
end

-- Brings the player to the start and puts them into a vehicle; steps: go, load, find, count, play
local function start(def)
    if run then stop("another one was chosen") end
    run = { def = def, step = "go", at = now(), k = 2, score = 0 }
    local p, q
    if def.jump then
        p, q = def.jump, def.target
    elseif def.courier then
        p = ROUTES.stops[1]
        q = ROUTES.stops[2]
    else
        p, q = def.route[1], def.route[2]
    end
    run.p = p
    run.heading = math.atan2(-(q[1] - p[1]), q[2] - p[2])
    log("%s starts", def.id)
    if def.models then
        for _, m in ipairs(def.models) do
            local h = vise.mm3_64(m)
            local _, ok = call("STREAMING::IS_MODEL_VALID", "u64->b", h)
            if ok == true then run.model, run.model_name = h, m break end
        end
        if not run.model then say(def.name, "No vehicle for this one in the game.") stop("no model") return end
        call("STREAMING::REQUEST_MODEL", "u64->", run.model)
    end
    local me = player()
    call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, p[1], p[2], p[3] + (def.boat and 3.0 or 2.0), false, false, false, 0.0)
    call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true)
    hud = { title = def.name, line = "Loading" }
end

local function next_parcel()
    local x, y = where(run.car or player())
    local S, pool = ROUTES.stops, {}
    for i, s in ipairs(S) do
        local d = math.sqrt((s[1] - x) ^ 2 + (s[2] - y) ^ 2)
        if d > 500 and d < 1500 + 150 * run.score then table.insert(pool, { i, d }) end
    end
    local c = #pool > 0 and pool[math.random(#pool)] or { math.random(#S), 1500 }
    run.goal = S[c[1]]
    -- roads are longer than the straight line; from 14 m/s for the first parcel to 26 m/s
    run.limit = now() + 1000 * (15 + 1.5 * c[2] / math.min(14 + run.score, 26))
    waypoint(run.goal)
end

local steps = {}
function steps.go()
    local d = run.def
    if now() - run.at < 5000 then return end -- the main script holds the player in the air until the ground carries
    if d.boat then run.p = { run.p[1], run.p[2], 0.5 } end
    if not d.models then
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", player(), run.p[1], run.p[2], run.p[3] + 1.1, false, false, false, 0.0)
        run.step, run.at = "count", now()
        return
    end
    local _, ok = call("STREAMING::HAS_MODEL_LOADED", "u64->b", run.model)
    if ok == true then
        call("VISE::_CREATE_VEHICLE", "u64,v3,f32->i32", run.model, run.p[1], run.p[2], run.p[3] + 0.8, run.heading)
        run.step, run.at = "find", now()
    elseif now() - run.at > 25000 then
        say(d.name, "The vehicle did not load. Try again.")
        stop("model did not load")
    end
end
function steps.find()
    local _, v = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", run.p[1], run.p[2], run.p[3], 12.0, "0x0", run.def.boat and 12294 or 70)
    local _, e = call("ENTITY::DOES_ENTITY_EXIST", "h->b", v)
    if type(v) == "string" and e == true then
        run.car = v
        call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", v, true, true)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", player(), false)
        call("PED::SET_PED_INTO_VEHICLE", "h,h,i32->", player(), v, -1)
        call("VEHICLE::SET_VEHICLE_ENGINE_ON", "h,b,b,b->", v, true, true, false)
        run.step, run.at = "count", now()
        log("%s: vehicle %s", run.def.id, run.model_name)
    elseif now() - run.at > 8000 then
        say(run.def.name, "The vehicle did not appear. Try again.")
        stop("vehicle not found")
    end
end
function steps.count()
    local left = 4 - (now() - run.at) // 1000
    if run.car then call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", run.car, left > 0 and now() - run.at > 900) end -- it settles first
    hud = { title = run.def.name, line = left > 3 and run.def.text or left > 0 and tostring(left) or "Go!", big = left <= 3 }
    if left > 0 then return end
    call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", player(), false)
    run.step, run.at = "play", now()
    if run.def.route then waypoint(run.def.route[2])
    elseif run.def.jump then waypoint(run.def.target) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", player(), run.p[1], run.p[2], run.p[3], false, false, false, 0.0) call("TASK::TASK_PARACHUTE", "h,b,b->", player(), true, false)
    else next_parcel() end
end
function steps.play()
    local d, ms = run.def, now() - run.at
    local e = run.car or player()
    local x, y, z = where(e)
    if not x then return end
    if d.route then
        local p = d.route[run.k]
        local far = math.sqrt((p[1] - x) ^ 2 + (p[2] - y) ^ 2)
        if far < d.radius and math.abs(z - p[3]) < 25 then
            run.k += 1
            if run.k > #d.route then finish(ms) return end
            waypoint(d.route[run.k])
        end
        local b = best(d.id)
        hud = { title = d.name, line = clock(ms), small = string.format("%d / %d   %d m   %s", run.k - 1, #d.route - 1, far, b and "Best " .. clock(b) or "Gold " .. clock(d.time[1] * 1000)) }
    elseif d.jump then
        local g = d.target
        local far = math.sqrt((g[1] - x) ^ 2 + (g[2] - y) ^ 2)
        hud = { title = d.name, line = string.format("%d m to the target", far), small = string.format("Height %d m", math.max(z - g[3], 0)) }
        run.low = z < d.jump[3] - 25 and (run.low or now()) or nil
        local still = run.lz and math.abs(z - run.lz) < 0.02
        run.lz, run.still = z, still and (run.still or now()) or nil
        if run.low and run.still and now() - run.still > 1500 then
            local score = math.max(0, math.floor(1000 - far * 4))
            local old = best("jump")
            if not old or score > old then vise.storage.set("vc2vi_best_jump", score) end
            pay(score * 5)
            say(d.name, string.format("%d m from the target   %d points   $%d%s", far, score, score * 5, old and score <= old and "   Best " .. old or "   New best"), 9)
            stop(string.format("landed %d m away", far))
        end
    else
        local g = run.goal
        local far = math.sqrt((g[1] - x) ^ 2 + (g[2] - y) ^ 2)
        local left = run.limit - now()
        hud = { title = d.name, line = clock(math.max(left, 0)), small = string.format("%d delivered   %d m   $%d for this one", run.score, far, 300 + 100 * run.score), hurry = left < 10000 }
        if far < 12 then
            pay(300 + 100 * run.score)
            run.score += 1
            next_parcel()
        elseif left <= 0 then
            local old = best("courier") or 0
            if run.score > old then vise.storage.set("vc2vi_best_courier", run.score) end
            say(d.name, string.format("Time is up. %d delivered   Best %d", run.score, math.max(old, run.score)), 9)
            stop(run.score .. " delivered")
        end
    end
end

-- A column of light and two rings where to go next, a thinner one after that
local function gate(p, radius, color)
    for _, h in ipairs({ 0.4, 3.0 }) do
        local px, py
        for i = 0, 16 do
            local a = i / 16 * math.pi * 2
            local qx, qy = p[1] + math.cos(a) * radius, p[2] + math.sin(a) * radius
            if px then Debug.line({ px, py, p[3] + h }, { qx, qy, p[3] + h }, { color = color, thickness = 3 }) end
            px, py = qx, qy
        end
    end
    Debug.line({ p[1], p[2], p[3] }, { p[1], p[2], p[3] + 60 }, { color = color, thickness = 4 })
end

local function menu()
    local rows = {}
    for i, d in ipairs(LIST) do
        local b = best(d.id)
        rows[i] = d.name .. (b and (d.route and "  (best " .. clock(b) .. ")" or "  (best " .. b .. ")") or "")
    end
    local ok, err = GameUI.menu(rows, { on_select = function(i) GameUI.close_menu() start(LIST[i]) end })
    log("menu %s %s", tostring(ok), tostring(err or ""))
end

local tick, told = 0, false
vise.on_tick(function()
    tick += 1
    GameUI.update()
    if tick % 60 == 0 and not told then
        local x, y, z = where(player())
        if x and x > 1300 and x < 5600 and y > 3200 and y < 8000 and tick > 1800 then
            told = true
            say("San Andreas Challenges", "Press F6 for races and courier work.", 8)
        end
    end
    if vise.input.just_pressed(KEY) then
        if run then
            say(run.def.name, "Given up.", 4)
            stop("given up")
        elseif GameUI.is_menu_open() then
            GameUI.close_menu()
        else
            menu()
        end
    end
    if not run then return end
    local ok, err = pcall(steps[run.step])
    if not ok then log("error: %s", tostring(err)) stop("error") return end
    if run and run.step == "play" then
        local d = run.def
        if d.route then
            gate(d.route[run.k], d.radius * 0.6, "yellow")
            if d.route[run.k + 1] then gate(d.route[run.k + 1], d.radius * 0.35, "white") end
        else
            gate(run.goal or d.target, 8, "yellow")
        end
    end
end)

-- another script can start one: vise.events.emit("vc2vi_start", number in the list) (used by the tests)
vise.events.on("vc2vi_start", function(n) if LIST[tonumber(n)] then start(LIST[tonumber(n)]) end end)

vise.ui.on_hud(function()
    local h = hud
    if not h then return end
    vise.ui.draw_rect(28, 28, 330, h.small and 78 or 56, 0.0, 0.0, 0.0, 0.55, 4.0)
    vise.ui.draw_text(42, 36, h.title, 1.0, 0.82, 0.3, 1.0)
    if h.hurry then vise.ui.draw_text(42, 58, h.line, 1.0, 0.35, 0.3, 1.0) else vise.ui.draw_text(42, 58, h.line, 1.0, 1.0, 1.0, 1.0) end
    if h.small then vise.ui.draw_text(42, 80, h.small, 0.8, 0.84, 0.9, 1.0) end
end)
vise.on_unload(function() stop("unloaded") end)
