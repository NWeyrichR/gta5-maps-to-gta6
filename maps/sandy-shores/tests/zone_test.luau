-- Which police and which zone the game knows at some places
local done = false
local function say(s, ...) vise.log("zone_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then return "ERR " .. tostring(r[2]) end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    if done then return end done = true
    for n, p in { sandy = { 4262, 3816, 3 }, paleto = { 1974, 6187, 31 }, chiliad = { 2900, 5700, 760 }, city = { 1200, -900, 6 }, city2 = { -500, 300, 6 }, west = { -3000, 1000, 5 }, keys = { -6800, -5500, 5 } } do
        say("%s jurisdiction %s", n, tostring(call("LAW::_GET_JURISDICTION_AT_COORDS", "v3->u32", p[1], p[2], p[3])))
    end
    for i = 0, 40 do say("entry %d count %s", i, tostring(call("LAW::_GET_JURISDICTION_ENTRY_COUNT", "u32,i32->i32", i, 0))) if i > 3 then break end end
end)
