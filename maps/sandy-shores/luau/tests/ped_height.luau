-- Height above the ground of the people around the player: about 1.0 = standing, much less = sunk in, much more = floating.
local t, seen = 0, {}
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then return nil, tostring(r[2]) end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t % 10 ~= 0 or t > 1500 then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    if not x then return end
    local a, d = t * 0.7, 5 + (t / 10 * 7) % 70 -- look around in a widening ring
    local out = buffer.create(16)
    local found, why = call("PED::GET_CLOSEST_PED", "v3,f32,b,b,buf,b,b,b,b->b", x + d * math.cos(a), y + d * math.sin(a), z, 12.0, true, true, out, false, false, false, false)
    if found == nil and t == 10 then vise.log("ped_height: " .. tostring(why)) end
    if found == true then
        local h = buffer.readstring(out, 0, 16)
        if h ~= me and not seen[h] then
            local up = call("ENTITY::GET_ENTITY_HEIGHT_ABOVE_GROUND", "h->f32", h)
            local px, py, pz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", h, true)
            local car = call("PED::IS_PED_IN_ANY_VEHICLE", "h,b,b,b->b", h, false, false, false)
            if up then seen[h] = true vise.log(string.format("ped_height: %.2f at %.1f %.1f %.1f car %s", up, px or 0, py or 0, pz or 0, tostring(car))) end
        end
    end
end)
