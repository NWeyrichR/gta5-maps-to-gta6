-- Are GTA VI's plants and rocks of the instance lists solid? The player walks straight at each one from 4 m west to 4 m east; the log says how near the middle they came and where they ended.
-- name, x, y, z
local P = {
    { "prop_am_fence_chainlink_02c", 4088.470, 3415.945, 9.874 },
    { "prop_am_fence_wood_19b", 4047.865, 3383.765, 9.423 },
    { "prop_am_barrier_warning_board_01b", 3975.109, 3376.050, 9.426 },
    { "prop_am_barrier_noentry_01a", 3978.755, 3363.572, 9.382 },
    { "prop_am_barrier_metal_01a", 3961.767, 3378.924, 9.491 },
    { "prop_am_bin_04a", 3953.895, 3363.080, 9.382 },
    { "prop_am_dumpster_07a", 3944.200, 3353.476, 9.382 },
}
local WALK = "0x" .. "FFFFFFFF" .. "3F800000"
local WAIT, LOAD = 900, 350
local t, i, near, far, top = 0, 0, 99, 0, -99
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("solid: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local function me() return call("PLAYER::PLAYER_PED_ID", "->h") end
local function pos() return call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me(), true) end
vise.on_tick(function()
    if i > #P then return end
    t += 1
    local k = t % WAIT
    if k == 1 then
        if P[i] then vise.log(string.format("solid: %s nearest %.2f end x %.2f highest %.2f %s", P[i][1], near, far, top, (far > 2.5 and near < .35) and "WALKED THROUGH" or far > 2.5 and "went round" or "STOPPED")) end
        i += 1; near, far, top = 99, -9, -99
        if not P[i] then vise.log("solid: end") return end
        call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 12, 0, 0, true)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me(), P[i][2] - 4, P[i][3], P[i][4] + 1.6, false, false, false, 0.0)
    elseif P[i] and k == LOAD then
        call("TASK::TASK_GO_STRAIGHT_TO_COORD", "h,v3,u64,u64,u64,u64,u64,u64,u64,u64->", me(), P[i][2] + 4, P[i][3], P[i][4] + 1.0, WALK, "0x0", "0x0", "0x0", "0x0", "0x0", "0x0", "0x0")
    elseif P[i] and k > LOAD then
        local x, y, z = pos()
        if x then near = math.min(near, math.sqrt((x - P[i][2]) ^ 2 + (y - P[i][3]) ^ 2)); far = x - P[i][2]; if near < 1.2 then top = math.max(top, z - 1 - P[i][4]) end end
        if k == LOAD + 260 then vise.log("tour: ready solid_" .. i) end
    end
end)
