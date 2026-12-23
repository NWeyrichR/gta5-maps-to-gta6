-- What is on the screen while the game starts: a line whenever one of these values changes
local t, last = 0, ""
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then return "err" end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t > 4000 then return end
    local x, y, z = call("CAMERA::GET_FINAL_RENDERED_CAM_COORD", "->v3")
    local where = type(z) == "number" and string.format("%d %d %d", x // 20 * 20, y // 20 * 20, z // 20 * 20) or "?"
    local s = string.format("switch %s state %s type %s, loading %s, faded %s, game camera %s, camera near %s", tostring(call("STREAMING::IS_PLAYER_SWITCH_IN_PROGRESS", "->b")), tostring(call("STREAMING::GET_PLAYER_SWITCH_STATE", "->i32")),
        tostring(call("STREAMING::GET_PLAYER_SWITCH_TYPE", "->i32")), tostring(call("SCRIPT::GET_IS_LOADING_SCREEN_ACTIVE", "->b")), tostring(call("CAMERA::IS_SCREEN_FADED_OUT", "->b")), tostring(call("CAMERA::IS_GAMEPLAY_CAM_RENDERING", "->b")), where)
    if s ~= last then last = s vise.log(string.format("load_cam: tick %d %s", t, s)) end
end)
