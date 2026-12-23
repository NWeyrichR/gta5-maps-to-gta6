-- A look at one place from a camera of its own; the player stays where they are, so nobody there changes their mind.
local X, Y, Z, D = 4187.0, 3708.0, 4.0, 22.0
local t, cam = 0, nil
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("look_at: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if t == 1 then
        call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 12, 0, 0, true)
        local me = call("PLAYER::PLAYER_PED_ID", "->h")
        cam = call("CAMERA::CREATE_CAMERA", "u32,b->i32", 0x19286A9, true) or call("CAMERA::CREATE_CAMERA", "u32,b->i32", 26379945, true)
        if cam then
            call("CAMERA::SET_CAM_COORD", "i32,v3,b->", cam, X - D * 0.7, Y - D * 0.7, Z + 13.0, false)
            call("CAMERA::POINT_CAM_AT_COORD", "i32,v3->", cam, X, Y, Z)
            call("CAMERA::SET_CAM_FOV", "i32,f32->", cam, 60.0)
        end
        vise.log("look_at: camera " .. tostring(cam))
        if cam then call("CAMERA::SET_CAM_ACTIVE", "i32,b->", cam, true) call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", true, false, 0, true, false, 0) end
    end
end)
vise.on_unload(function() call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, false, 0, true, false, 0) if cam then call("CAMERA::DESTROY_CAM", "i32,b->", cam, false) end end)
