-- Props as fragments: a stock one beside ours, in a row in front of the sheriff's station; each is loaded, made, watched, then hit by a small explosion.
local N = { "prop_am_barrel_metal_01a", "vc2vi_fa", "vc2vi_fb", "prop_barrel_01a", "prop_bin_07c", "prop_sign_road_01a" }
local X, Y, Z, STEP = 4246.0, 3800.0, 3.9, 3.0
local t, i, w, ob = 0, 1, 0, {}
local checked = false
local function say(s, ...) vise.log("props_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local function where(o) local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", o, false) return string.format("%.2f %.2f %.2f", x or 0, y or 0, z or 0) end
vise.on_tick(function()
    t += 1
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if t == 60 then call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, X + 7, Y - 7, 5.0, false, false, false, 0.0) call("ENTITY::SET_ENTITY_HEADING", "h,f32->", me, 0.0) end
    if t < 400 then return end
    if not checked then checked = true for _, n in ipairs(N) do say("%s valid %s", n, tostring(call("STREAMING::IS_MODEL_VALID", "u64->b", vise.mm3_64(n)))) end end
    if i <= #N then
        local h = vise.mm3_64(N[i]) w += 1
        local x = X + (i - 1) * STEP
        if w == 1 then say("asking for %s", N[i]) call("STREAMING::REQUEST_MODEL", "u64->", h)
        elseif not ob[i] and call("STREAMING::HAS_MODEL_LOADED", "u64->b", h) == true then

            say("%s loaded, making it", N[i]) say("made %s", tostring(call("VISE::_CREATE_OBJECT", "u64,v3,b->i32", h, x, Y, Z, true))) ob[i] = { x = x, h = h, t = t }
        elseif ob[i] and t - ob[i].t == 30 then
            ob[i].o = call("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "v3,f32,u64,b,b,b->h", x, Y, Z, 4.0, h, false, false, false)
            say("%s is at %s", N[i], ob[i].o and where(ob[i].o) or "?") i, w = i + 1, 0
        elseif w > 300 then say("%s does not load", N[i]) i, w = i + 1, 0 end
        if i > #N then w = t end
        return
    end
    local d = t - w
    if d % 120 == 60 and d < 900 then for k, o in pairs(ob) do if o.o then say("t+%d %s %s broken %s", d, N[k], where(o.o), tostring(call("OBJECT::HAS_OBJECT_BEEN_BROKEN", "h,b->b", o.o, false))) end end end
    if d == 300 then for k = 1, #N do call("FIRE::ADD_OWNED_EXPLOSION", "h,v3,i32,f32,b,b,f32->", me, X + (k - 1) * STEP, Y + 1.2, Z + 0.3, 0, 0.3, true, false, 0.3) end say("bang") end
end)
