-- which full tiles does the game hold in memory? every 10 s; RELEASE=true also gives them all back
local RELEASE = false
local T = {--TILES--} -- {"name", megabytes}
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local t = 0
vise.on_tick(function()
    t += 1
    if t % 600 ~= 1 then return end
    local n, mb = 0, 0
    for _, e in ipairs(T) do
        local _, ok = call("STREAMING::HAS_MODEL_LOADED", "u64->b", vise.mm3_64(e[1]))
        if ok then n += 1; mb += e[2]; if RELEASE then call("STREAMING::SET_MODEL_AS_NO_LONGER_NEEDED", "u64->", vise.mm3_64(e[1])) end end
    end
    vise.log(string.format("vc2vi loaded: %d full pieces, %.0f MB", n, mb))
end)
