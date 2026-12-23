-- Is the wanted level blocked here, and by what: values read once a second after two stars are asked for
local t = 0
local function say(s, ...) vise.log("wanted_test: " .. string.format(s, ...)) end
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then say("%s: %s", f, tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t < 1200 or t > 9000 or t % 60 ~= 1 then return end
    local me = call("PLAYER::PLAYER_ID", "->h")
    if t == 1201 then
        say("disabled %s, most %s", tostring(call("PLAYER::_IS_WANTED_LEVEL_DISABLED", "h->b", me)), tostring(call("PLAYER::GET_MAX_WANTED_LEVEL", "->i32")))
        call("PLAYER::SET_PLAYER_WANTED_LEVEL", "h,i32->", me, 2)
    end
    say("t %d level %s score %s", t, tostring(call("PLAYER::GET_PLAYER_WANTED_LEVEL", "h->i32", me)), tostring(call("LAW::GET_WANTED_SCORE", "h->i32", me)))
end)
