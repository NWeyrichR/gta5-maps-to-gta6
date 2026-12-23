-- challenge_test: an autopilot runs the challenges to their end (vc2vi_auto_paths: dense routes); results are in the "vc2vi challenges:" lines.
local PATHS, ROUTES = require("vc2vi_auto_paths"), require("vc2vi_routes")
local LAKE = { { 4040, 4250, 0.5 }, { 3760, 4330, 0.5 }, { 3420, 4260, 0.5 }, { 3080, 4300, 0.5 }, { 2800, 4180, 0.5 }, { 2960, 3960, 0.5 }, { 3300, 3990, 0.5 }, { 3640, 4060, 0.5 }, { 4040, 4250, 0.5 } }
local RUNS = { { 3, PATHS.grapeseed, 50 }, { 4, LAKE, 50, true }, { 2, PATHS.express, 50 }, { 1, PATHS.downhill, 35 }, { 5 } }
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local i, t, k, began, hop, low = 0, 0, 2, 0, 1, 0
local function say(...) vise.log("vc2vi auto: " .. string.format(...)) end
local function nxt() i += 1 k, began, hop, low = 2, t, 1, 0 if RUNS[i] then vise.events.emit("vc2vi_start", RUNS[i][1]) end end
vise.on_tick(function()
    t += 1
    if t < 60 then return end
    if i == 0 then nxt() end
    local r = RUNS[i]
    if not r then if i == #RUNS + 1 then say("done") i += 1 end return end
    if t - began < 1300 then return end -- loading and the countdown
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    local _, car = call("PED::GET_VEHICLE_PED_IS_USING", "h,b->h", me, false)
    if t - began > 16000 then say("run %d took too long, at point %d", r[1], k) nxt() return end
    if not r[2] then -- courier: jumps from stop to stop, one of them is the goal
        if t % 20 == 0 then
            local s = ROUTES.stops[hop]
            if not s then say("courier: all stops seen") nxt() return end
            call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", car, s[1], s[2], s[3] + 1, false, false, false, 0.0)
            hop += 1
        end
        return
    end
    local P = r[2]
    local _, x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", car, true)
    if not z then return end
    while k <= #P and (P[k][1] - x) ^ 2 + (P[k][2] - y) ^ 2 < 12 ^ 2 do k += 1 end
    if k > #P then say("run %d at the end, lowest %.1f m against the road, %d ticks", r[1], low, t - began) nxt() return end
    low = math.min(low, z - P[k][3])
    if t % 900 == 0 then say("run %d point %d of %d at %.0f %.0f %.1f", r[1], k, #P, x, y, z) end
    local dx, dy = P[k][1] - x, P[k][2] - y
    local d = math.max(0.1, math.sqrt(dx * dx + dy * dy))
    local _, _, _, vz = call("ENTITY::GET_ENTITY_VELOCITY", "h,i32->v3", car, -1)
    call("ENTITY::SET_ENTITY_HEADING", "h,f32->", car, math.atan2(-dx, dy))
    local up = r[4] and (vz or 0) or math.clamp((P[k][3] + 0.8 - z) / d * r[3], -25, 25)
    call("ENTITY::SET_ENTITY_VELOCITY", "h,v3->", car, dx / d * r[3], dy / d * r[3], up)
end)
