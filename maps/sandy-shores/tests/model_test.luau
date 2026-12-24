-- Does the game know these models here? Valid, in the image, loaded after a request; then an object of each beside the player.
local N = { "prop_am_fence_chainlink_08c", "prop_am_bin_04a", "prop_am_barrier_plastic_01a", "prop_am_barrier_warning_board_01a", "rock_granite_rough_lrg_02", "prop_am_fence_barrier_metal_01b", "prop_am_dumpster_07a", "prop_am_rub_litter_01a" }
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then return "ERR " .. tostring(r[2]):sub(1, 80) end return table.unpack(r, 2, r.n) end
local t, X, Y, Z = 0, nil, nil, nil
local made = {}
vise.on_tick(function()
    t += 1
    if t == 1 then
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", call("PLAYER::PLAYER_PED_ID", "->h"), 4060.0, 3401.0, 11.5, false, false, false, 0.0)
    elseif t == 200 then
        X, Y, Z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", call("PLAYER::PLAYER_PED_ID", "->h"), true)
        for _, n in N do local h = vise.mm3_64(n) vise.log(string.format("model: %s cdimage %s valid %s", n, tostring(call("STREAMING::IS_MODEL_IN_CDIMAGE", "u64->b", h)), tostring(call("STREAMING::IS_MODEL_VALID", "u64->b", h)))) end
    elseif t > 200 and t < 1500 and t % 20 == 0 then
        for i, n in N do
            local h = vise.mm3_64(n)
            if not made[i] then
                if call("STREAMING::HAS_MODEL_LOADED", "u64->b", h) == true then
                    made[i] = true; vise.log("model: " .. n .. " loaded at tick " .. t .. " made " .. tostring(call("VISE::_CREATE_OBJECT", "u64,v3,b->i32", h, X - 6 - i, Y - 12 + i * 3, Z, false)))
                else call("STREAMING::REQUEST_MODEL", "u64->", h) end
            end
        end
    elseif t == 1500 then for i, n in N do if not made[i] then vise.log("model: " .. n .. " NEVER LOADED") end end vise.log("model: end")
    end
end)
