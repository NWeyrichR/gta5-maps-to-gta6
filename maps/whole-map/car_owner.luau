-- car_owner: every vehicle near the player asked by model: is it one of the models our own traffic makes (GET_CLOSEST_VEHICLE with that model finds the same handle)? And the script that owns it. "owner:" lines
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then return "error " .. tostring(r[2]) end return table.unpack(r, 2, r.n) end
local OURS = { "rancher", "emperor", "bobcatxl", "granger", "rebel", "mesa", "sanchez" }
local done
vise.on_tick(function()
    if done then return end done = true
    local X, Y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", call("PLAYER::PLAYER_PED_ID", "->h"), true)
    local seen = {}
    for a = -6, 6 do for b = -6, 6 do for _, z in ipairs({ -10, 5, 20, 35 }) do for _, flag in ipairs({ 70, 127 }) do
        local h = call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", X + a * 36, Y + b * 36, z, 22.0, "0x0", flag)
        if type(h) == "string" and not seen[h] and call("ENTITY::DOES_ENTITY_EXIST", "h->b", h) == true then
            seen[h] = true
            local x, y, cz = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", h, true)
            local mine = "none of ours"
            for _, n in ipairs(OURS) do for _, f in ipairs({ 70, 127 }) do
                if call("VEHICLE::GET_CLOSEST_VEHICLE", "v3,f32,u64,i32->h", x, y, cz, 3.0, vise.mm3_64(n), f) == h then mine = n end
            end end
            vise.log(string.format("owner: %.0f %.0f %.1f driver %s | %s | script %s", x, y, cz, tostring(call("VEHICLE::IS_VEHICLE_SEAT_FREE", "h,i32->b", h, -1) == false), mine, tostring(call("ENTITY::GET_ENTITY_SCRIPT", "h->u64", h))))
        end
    end end end end
    vise.log("owner: end")
end)
