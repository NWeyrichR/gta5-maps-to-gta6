-- VC2VI: names of places on the island. The name on screen when you arrive (no markers on the map).
local PLACES = { -- name, x, y, z, radius of the arrival notice, district?
    { "Ludendorff", 2400.0, 4530.0, 83.0, 330.0, true },
    { "Farmlands", 2850.0, 4600.0, 86.0, 260.0, true },
    { "River Valley", 3120.0, 4400.0, 70.0, 230.0, true },
    { "North Fields", 3800.0, 4330.0, 82.0, 330.0, true },
    { "Bobcat District", 4600.0, 4290.0, 50.0, 330.0, true },
    { "Ludendorff Cemetery", 2466.0, 4742.0, 89.0, 60.0 },
    { "Brad's Grave", 2460.0, 4776.0, 90.0, 9.0 },
    { "Ludendorff Church", 2448.0, 4689.0, 89.0, 28.0 },
    { "Ludendorff Cinema", 2352.0, 4544.0, 83.0, 45.0 },
    { "Warehouses", 2372.0, 4626.0, 83.0, 35.0 },
    { "Ludendorff Farm", 2765.0, 4657.0, 88.0, 60.0 },
    { "Grain Silos", 2706.0, 4599.0, 86.0, 30.0 },
    { "Beaver Statue", 2774.0, 4479.0, 88.0, 25.0 },
    { "River Bridge", 2930.0, 4384.0, 82.0, 30.0 },
    { "Railway Bridge", 3062.0, 4575.0, 88.0, 40.0 },
    { "Old Barn", 3668.0, 4266.0, 82.0, 45.0 },
    { "Bobcat Bank", 4505.0, 4159.0, 55.0, 45.0 },
}
local tick, inside, last = 0, {}, -9999
local function log(fmt, ...) vise.log("vc2vi places: " .. string.format(fmt, ...)) end
local line = nil

vise.on_tick(function()
    tick += 1
    if tick < 600 then return end
    if tick % 30 ~= 0 then return end
    if line and tick - last > 600 then -- about 5 s
        pcall(vise.native.call, "VISE::_CLEAR_OBJECTIVE", "u32->b", line)
        line = nil
    end
    local ok, me = pcall(vise.native.call, "PLAYER::PLAYER_PED_ID", "->h")
    if not ok then return end
    local ok2, x, y = pcall(vise.native.call, "ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    if not ok2 then return end
    local new, small = nil, math.huge
    for i, p in ipairs(PLACES) do
        local d = math.sqrt((p[2] - x) ^ 2 + (p[3] - y) ^ 2)
        if d < p[5] and not inside[i] then
            inside[i] = true
            if p[5] < small then new, small = p, p[5] end -- the most exact name wins
        elseif d > p[5] * 1.25 + 10 then
            inside[i] = nil
        end
    end
    if new and tick - last > 120 then
        last = tick
        -- one line of text; the hint box covers half the screen
        local ok3, id = pcall(vise.native.call, "VISE::_SHOW_OBJECTIVE", "buf,i32->u32", buffer.fromstring(new[1] .. ", North Yankton\0"), 0)
        local err = not ok3 and id or nil
        line = ok3 and id or nil
        log("arrived at %s%s", new[1], err and (" (" .. tostring(err) .. ")") or "")
    end
end)
