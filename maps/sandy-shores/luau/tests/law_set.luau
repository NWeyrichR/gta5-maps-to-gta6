-- Keeps one item set filled with all officers within 700 m, for tools/law_track.py; every second. The player goes to a second place after 15 s.
local t, s = 0, nil
local function call(f, g, ...) local r = table.pack(pcall(vise.native.call, f, g, ...)) if not r[1] then return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 5 then s = call("ITEMSETS::CREATE_ITEMSET", "b->i32", true) vise.log("lawset: id " .. tostring(s)) end
    if t == 900 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 4300.0, 3780.0, 8.0, false, false, false, 0.0) end
    if not s or t % 60 ~= 0 then return end
    local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
    call("ITEMSETS::_CLEAR_ITEMSET", "i32->", s)
    call("LAW::_GET_LAW_PEDS_IN_SPHERE", "v3,f32,i32->", x, y, z, 700.0, s)
end)
