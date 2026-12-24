-- cars_away: at the edge of the city: counts the game's own empty cars under our ground, deletes them, looks 12 s later, goes 700 m away for 8 s and comes back: do they return? "away:" lines
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("away: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local X, Y = 1768.0, -250.5
local OURS = {} for _, n in ipairs({ "rancher", "emperor", "bobcatxl", "granger", "rebel", "mesa", "sanchez" }) do OURS[string.upper(tostring(vise.mm3_64(n)))] = true end
local step, t0, frames = 0, nil, 0
local function find()
    local seen, out = {}, {}
    for a = -6, 6 do for b = -6, 6 do for _, z in ipairs({ -12, 5 }) do for _, flag in ipairs({ 70, 127 }) do
        local h = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X + a * 36, Y + b * 36, z, 22.0, "0x0", flag)
        if type(h) == "string" and not seen[h] and call("ENTITY::DOES_ENTITY_EXIST", "h->b", h) == true then
            seen[h] = true
            local _, _, cz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", h, true)
            local model = string.upper(tostring(call("ENTITY::GET_ENTITY_MODEL", "h->u64", h)))
            if (cz or 99) < 14 and call("VEHICLE::IS_VEHICLE_SEAT_FREE", "h,i32->b", h, -1) == true then table.insert(out, h) end
        end
    end end end end
    return out
end
local function go(x, y, z) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", call("PLAYER::PLAYER_PED_ID", "->h"), x, y, z, false, false, false, 0.0) end
vise.on_tick(function()
    local now = call("MISC::GET_GAME_TIMER", "->i32")
    frames += 1
    if not t0 then t0 = now go(X, Y, 35.0) return end
    local t = now - t0
    local function next_step() step += 1 t0 = now frames = 0 end
    if step == 0 and t > 9000 then next_step()
    elseif step == 1 and t > 8000 then
        local fps, l = frames * 1000 / t, find()
        for _, h in ipairs(l) do
            call("ENTITY::SET_ENTITY_AS_MISSION_ENTITY", "h,b,b->", h, true, true)
            call("VEHICLE::DELETE_VEHICLE", "buf->", buffer.fromstring(h))
        end
        vise.log(string.format("away: before %d cars, %.1f fps", #l, fps)) next_step()
    elseif step == 2 and t > 2000 then vise.log("away: 2 s after deleting: " .. #find()) next_step()
    elseif step == 3 and t > 8000 then vise.log(string.format("away: 10 s after: %.1f fps, %d cars", frames * 1000 / t, #find())) go(2300, -950, 40.0) next_step()
    elseif step == 4 and t > 8000 then go(X, Y, 35.0) next_step()
    elseif step == 5 and t > 10000 then vise.log("away: gone and back: " .. #find()) vise.log("away: end") next_step() end
end)
