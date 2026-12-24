-- bank_test: walks 9 s against the wall of the bank from the service road, then stands 6 s on the plaza above, on the lid behind the bank. "bank:" lines
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("bank: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local WALK = "0x" .. "FFFFFFFF" .. "3F800000" -- time -1, speed 1.0
local P = { { "service road to the wall", 2424.0, -592.0, 31.8, 2416.0, -575.0 }, { "plaza over the old hole", 2418.0, -570.0, 46.2 }, { "lid", 2425.0, -485.0, 30.4 } }
local i, t0 = 0, nil
vise.on_tick(function()
    if i > #P then return end
    local now, me = call("MISC::GET_GAME_TIMER", "->i32"), call("PLAYER::PLAYER_PED_ID", "->h")
    if t0 and now - t0 < 9000 then
        if P[i][5] and now - t0 > 2000 and not P[i].go then P[i].go = true call("TASK::TASK_GO_STRAIGHT_TO_COORD", "h,v3,u64,u64,u64,u64,u64,u64,u64,u64->", me, P[i][5], P[i][6], P[i][4], WALK, "0x0", "0x0", "0x0", "0x0", "0x0", "0x0", "0x0") end
        return
    end
    if i > 0 then local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true) vise.log(string.format("bank: %s: put at %.1f %.1f %.1f, now %.1f %.1f %.1f", P[i][1], P[i][2], P[i][3], P[i][4], x, y, z)) end
    i += 1 t0 = now
    if i > #P then vise.log("bank: end") return end
    call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, P[i][2], P[i][3], P[i][4], false, false, false, 0.0)
end)
