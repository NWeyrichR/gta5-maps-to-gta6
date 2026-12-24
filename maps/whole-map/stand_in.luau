-- stand_in: puts the player inside interiors one after the other, 7 s each: does the floor hold? "stand:" lines
local function call(f, s, ...) return select(2, pcall(vise.native.call, f, s, ...)) end
local P = { { "dt1_03_carpark", 2383.7, -534.0, 31.3 }, { "dt1_05_carpark", 2541.2, -567.2, 32.1 }, { "dt1_rd1_tun", 2604.9, -451.6, 28.3 }, { "kt1_03_carpark_int", 1724.2, -456.4, 24.3 }, { "sm20_tun2", 988.0, -609.5, 10.1 }, { "v_barbers", 1117.1, -967.3, 6.0 } }
local i, t0, tick = 0, nil, 0
vise.on_tick(function()
    if i > #P then return end
    local now, me = call("MISC::GET_GAME_TIMER", "->i32"), call("PLAYER::PLAYER_PED_ID", "->h")
    if t0 and now - t0 < 7000 then return end
    if i > 0 then
        local _, x, y, z = pcall(vise.native.call, "ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        vise.log(string.format("stand: %s floor %.1f, now at %.1f %.1f %.1f: %s", P[i][1], P[i][4], x, y, z, math.abs(z - P[i][4]) < 2.2 and "holds" or "FALLS"))
    end
    i += 1 t0 = now
    if i > #P then vise.log("stand: end") return end
    call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, P[i][2], P[i][3], P[i][4] + 1.1, false, false, false, 0.0)
end)
