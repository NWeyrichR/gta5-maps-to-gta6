-- Where is every officer? The game only tells how many are in a sphere: halve the sphere until each is found to 3 m. One round every 4 s.
local t, bad, set, work, found = 0, {}, nil, nil, nil
local function say(s, ...) vise.log("police_where: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then if not bad[f] then bad[f] = true say("%s: %s", f, tostring(r[2])) end return nil end return table.unpack(r, 2, r.n) end
local function many(x, y, z, r) call("ITEMSETS::_CLEAR_ITEMSET", "i32->", set) call("LAW::_GET_LAW_PEDS_IN_SPHERE", "v3,f32,i32->", x, y, z, r, set) return call("ITEMSETS::GET_ITEMSET_SIZE", "i32->i32", set) or 0 end
vise.on_tick(function()
    t += 1
    if t == 1 then set = call("ITEMSETS::CREATE_ITEMSET", "b->i32", true) end
    if t > 3000 or not set then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if not work and t % 240 == 10 then
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        work, found = { { x, y, z, 400.0 } }, {}
    end
    if not work then return end
    for _ = 1, 60 do
        local q = table.remove(work)
        if not q then
            table.sort(found, function(a, b) return a[1] < b[1] end)
            local s, last = {}, nil
            for _, f in ipairs(found) do
                if not (last and math.abs(f[1] - last[1]) < 5 and math.abs(f[2] - last[2]) < 5) then
                    local ok, _, on = nil, nil, nil
                    s[#s + 1] = string.format("%.0f %.0f", f[1], f[2])
                    last = f
                end
            end
            say("t %d: %s", t, table.concat(s, ", "))
            work = nil
            return
        end
        local x, y, z, h = q[1], q[2], q[3], q[4] -- a square of half side h, inside a sphere tall enough for hills
        if many(x, y, z, math.sqrt(2 * h * h + 40 * 40 * (h > 12 and 1 or 0)) + (h <= 12 and 9 or 0)) > 0 then
            if h < 4 then found[#found + 1] = { x, y } else
                h /= 2
                for a = -1, 1, 2 do for b = -1, 1, 2 do work[#work + 1] = { x + a * h, y + b * h, z, h } end end
            end
        end
    end
end)
