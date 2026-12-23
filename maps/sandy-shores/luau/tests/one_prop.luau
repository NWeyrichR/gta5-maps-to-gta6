-- Loads one fragment and makes it; N is filled in by tools/one_prop.sh. Slow on purpose: waits up to 60 s.
local N, X, Y, Z = "@NAME", @X, 3800.0, 4.6
local w, made = 0, false
local function say(s, ...) vise.log("one_prop: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    if w > 3600 then return end
    w += 1
    local h = vise.mm3_64(N)
    if w % 120 == 1 and not made then call("STREAMING::REQUEST_MODEL", "u64->", h) end
    if not made and call("STREAMING::HAS_MODEL_LOADED", "u64->b", h) == true then
        made = true say("%s loaded after %d ticks", N, w)
        call("VISE::_CREATE_OBJECT", "u64,v3,b->i32", h, X, Y, Z, true) w = 3000
    elseif made and w % 100 == 0 then
        local o = call("OBJECT::GET_CLOSEST_OBJECT_OF_TYPE", "v3,f32,u64,b,b,b->h", X, Y, Z, 30.0, h, false, false, false)
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", o, false)
        say("%s at %.2f %.2f %.2f", N, x or 0, y or 0, z or 0)
    elseif w == 3600 then say("%s never loaded", N) end
end)
