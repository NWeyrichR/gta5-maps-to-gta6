-- no_parked: while it runs every switch for the game's own vehicles is off
local bad = {}
local function call(f, s, ...) local ok, e = pcall(vise.native.call, f, s, ...) if not ok and not bad[f] then bad[f] = true vise.log("noparked: " .. f .. ": " .. tostring(e)) end end
local n = 0
vise.on_tick(function()
    n += 1
    for _, k in ipairs({ "SET_PARKED_VEHICLE_DENSITY", "SET_VEHICLE_DENSITY", "SET_RANDOM_VEHICLE_DENSITY", "SET_AMBIENT_VEHICLE_RANGE" }) do call("VEHICLE::" .. k .. "_MULTIPLIER_THIS_FRAME", "f32->", 0.0) end
    if n % 60 == 1 then call("VEHICLE::SET_ALL_VEHICLE_GENERATORS_ACTIVE_IN_AREA", "v3,v3,b,b->", -800.0, -3000.0, -200.0, 5500.0, 7800.0, 300.0, false, true) end
end)
