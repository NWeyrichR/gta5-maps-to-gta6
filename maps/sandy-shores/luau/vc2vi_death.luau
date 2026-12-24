-- Calm death and plain cameras. O turns it all on and off (on at the start).
--  * you stand up again exactly where you died: nothing fades, nothing is loaded again
--  * no colour change and no blur, no death camera, no slow crash camera, no cinematic camera
local KEY = "O"
local LIE = 1300          -- milliseconds on the ground before you get up: the game cuts to its death camera after about 1800
local on, t, dead_at, spot, calm, slow, tries, behind = true, 0, nil, nil, 0, 0, 0, false

local function say(s, ...) vise.log("vc2vi_death: " .. string.format(s, ...)) end

local function call(f, s, ...)
    local r = table.pack(pcall(vise.native.call, f, s, ...))
    if not r[1] then
        if slow < 20 then slow += 1 say("%s: %s", f, tostring(r[2])) end
        return nil
    end
    return table.unpack(r, 2, r.n)
end
local function tell(words)
    call("VISE::_SHOW_SUBTITLE", "buf,i32->u32", buffer.fromstring(words .. "\0"), 3500)
end
local function clean() -- the look of a death or a crash: effects on the picture, and time running slowly
    call("GRAPHICS::ANIMPOSTFX_STOP_ALL", "->")
    call("GRAPHICS::CLEAR_TIMECYCLE_MODIFIER", "->")
    call("MISC::SET_TIME_SCALE", "f32->", 1.0)
end
vise.on_tick(function()
    t += 1
    if vise.input.just_pressed(KEY) then
        on = not on
        tell(on and "Calm death: on" or "Calm death: off")
        say(on and "on" or "off")
        dead_at = nil
    end
    if not on then return end
    local me = call("PLAYER::PLAYER_PED_ID", "->h")
    if not me then return end
    call("CAMERA::_FORCE_CINEMATIC_CAM_RENDERING", "b,b->", false, false)
    call("CAMERA::_FORCE_CINEMATIC_VEHICLE_CAM", "b->", false)
    if call("CAMERA::IS_CINEMATIC_CAM_RENDERING", "->b") == true then call("CAMERA::_TRIGGER_CINEMATIC_CAM_EXIT", "->") end
    if call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", me, true) == true then
        if not dead_at then
            dead_at, tries = call("MISC::GET_GAME_TIMER", "->i32") or 0, 0
            local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, false)
            spot = { x, y, z, call("ENTITY::GET_ENTITY_HEADING", "h->f32", me) or 0 }
            say("died at %.1f %.1f %.1f", x or 0, y or 0, z or 0)
        end
        clean()
        local down = (call("MISC::GET_GAME_TIMER", "->i32") or 0) - dead_at
        if down >= LIE + 500 * tries and spot[1] then
            tries += 1
            call("NETWORK::NETWORK_RESURRECT_LOCAL_PLAYER", "v3,f32,i32,i32,h,b->", spot[1], spot[2], spot[3], spot[4] , 0, 0, string.rep("\0", 16), false)
            local still = call("PED::IS_PED_DEAD_OR_DYING", "h,b->b", call("PLAYER::PLAYER_PED_ID", "->h"), true)
            say("got up after %d ms: %s", down, tostring(still ~= true))
            behind = true
            calm = t + 240
        end
    elseif behind and call("CAMERA::IS_GAMEPLAY_CAM_RENDERING", "->b") == true then -- the normal camera is back: put it behind you
        call("CAMERA::_RESET_GAMEPLAY_CAM_HEADING_AND_PITCH", "->")
        behind, dead_at = false, nil
    elseif dead_at then
        dead_at = nil
    end
    if t < calm then clean() end
end)
say("ready, %s turns it on and off", KEY)
