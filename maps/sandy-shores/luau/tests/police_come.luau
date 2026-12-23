-- Do the officers reach a wanted player? A blast at the station, then every 2 s: officers sent for the player, and officers within 15, 40, 100, 250 and 500 m.
local t, bad, set = 0, {}, nil
local function say(s, ...) vise.log("police_come: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then if not bad[f] then bad[f] = true say("%s: %s", f, tostring(r[2])) end return nil end return table.unpack(r, 2, r.n) end
local X, Y = 4371.0, 3944.0
local function size() return call("ITEMSETS::GET_ITEMSET_SIZE", "i32->i32", set) or -1 end
vise.on_tick(function()
    t += 1
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 1 then set = call("ITEMSETS::CREATE_ITEMSET", "b->i32", true) call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 4285.0, 3842.0, 6.0, false, false, false, 0.0) end
    if t == 240 or t == 300 then call("FIRE::ADD_OWNED_EXPLOSION", "h,v3,i32,f32,b,b,f32->", me, 4257.0, 3824.0, 3.4, 0, 1.0, true, false, 1.0) say("blast") end
    if t == 420 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X, Y, 6.0, false, false, false, 0.0) say("150 m further on") end
    if t % 120 ~= 0 or t > 9000 or not set then return end
    local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    call("ITEMSETS::_CLEAR_ITEMSET", "i32->", set) call("LAW::_GET_DISPATCHED_LAW_PEDS_FOR_PED", "h,i32->", me, set)
    local s = { "sent " .. size() }
    for _, r in ipairs({ 15.0, 40.0, 100.0, 250.0, 500.0 }) do
        call("ITEMSETS::_CLEAR_ITEMSET", "i32->", set) call("LAW::_GET_LAW_PEDS_IN_SPHERE", "v3,f32,i32->", x, y, z, r, set)
        s[#s + 1] = string.format("%dm %d", r, size())
    end
    say("%d %s", t, table.concat(s, ", "))
end)
