-- tries the game's own black screen while the start camera is on; writes what each form does
local t = 0
local FORMS = { {0,0,0,0,0,false,0,0}, {0,1000,0,0,0,false,0,0}, {0,0,1000,0,0,false,0,0}, {0,0,0,1000,0,false,0,0}, {0,0,0,0,1000,false,0,0}, {0,0,0,0,0,true,0,0}, {1,0,0,0,0,false,0,0}, {2,0,0,0,0,false,0,0} }
local function call(f, s, ...) local ok, v = pcall(vise.native.call, f, s, ...) if not ok then vise.log("fade_test: " .. f .. " " .. tostring(v)) return nil end return v end
vise.on_tick(function()
    t += 1
    local k, r = (t - 1) // 240 + 1, (t - 1) % 240
    local F = FORMS[k] if not F then return end
    if r == 0 then call("CAMERA::_INITIATE_SCREEN_FADE_OUT", "i32,i32,i32,i32,i32,b,i32,i32->", table.unpack(F)) end
    if r == 100 then vise.log(string.format("fade_test: form %d faded out %s in %s", k, tostring(call("CAMERA::IS_SCREEN_FADED_OUT", "->b")), tostring(call("CAMERA::IS_SCREEN_FADED_IN", "->b")))) end
    if r == 120 then call("CAMERA::_REVOKE_SCREEN_FADE_OUT", "i32,i32,i32->", F[1], 500, 0) end
    if r == 235 then vise.log(string.format("fade_test: form %d after giving back: out %s in %s", k, tostring(call("CAMERA::IS_SCREEN_FADED_OUT", "->b")), tostring(call("CAMERA::IS_SCREEN_FADED_IN", "->b")))) end
end)
