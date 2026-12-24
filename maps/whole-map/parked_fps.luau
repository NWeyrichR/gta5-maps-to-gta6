-- parked_fps: frame rate at one place with the game's parked cars allowed / switched off. They only come (or go) with a new visit: every turn goes 800 m away for 4 s, comes back, waits 6 s, counts 8 s. Our own traffic script has to be away. "pfps:" lines
local function call(f, s, ...) return select(2, pcall(vise.native.call, f, s, ...)) end
local turn, phase, t0, frames, tick = 1, 0, nil, 0, 0
local function gen(on) call("VEHICLE::SET_ALL_VEHICLE_GENERATORS_ACTIVE_IN_AREA", "v3,v3,b,b->", -800.0, -3000.0, -200.0, 5500.0, 7800.0, 300.0, on, true) end
local function go(x, y, z) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", call("PLAYER::PLAYER_PED_ID", "->h"), x, y, z, false, false, false, 0.0) end
vise.on_tick(function()
    if turn > 4 then return end
    tick += 1 frames += 1
    local now, off = call("MISC::GET_GAME_TIMER", "->i32"), turn % 2 == 0
    if off then for _, k in ipairs({ "SET_PARKED_VEHICLE_DENSITY", "SET_VEHICLE_DENSITY", "SET_RANDOM_VEHICLE_DENSITY", "SET_AMBIENT_VEHICLE_RANGE" }) do call("VEHICLE::" .. k .. "_MULTIPLIER_THIS_FRAME", "f32->", 0.0) end end
    if tick % 60 == 1 then gen(not off) end
    if phase == 0 then go(2300.0, -950.0, 40.0) phase = 1 t0 = now
    elseif phase == 1 and now - t0 > 4000 then go(1790.0, -95.0, 40.0) phase = 2 t0 = now
    elseif phase == 2 and now - t0 > 6000 then phase = 3 t0 = now frames = 0
    elseif phase == 3 and now - t0 > 8000 then
        vise.log(string.format("pfps: %s %.1f fps", off and "off" or "on ", frames * 1000 / (now - t0)))
        turn += 1 phase = 0
        if turn > 4 then gen(false) vise.log("pfps: end") end
    end
end)
