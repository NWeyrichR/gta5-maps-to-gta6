-- Photo tour: the player is put near a place, a camera of its own looks at it, and the log says when the picture can be taken.
-- name, player x y z, camera x y z, target x y z
local P = {
    { "gal_00", 4103.7, 3410.2, 11.1, 4101.3, 3409.5, 13.5, 4091.2, 3406.6, 10.9 },
    { "gal_01", 4092.2, 3406.9, 10.9, 4089.8, 3406.2, 13.3, 4079.7, 3403.2, 10.7 },
    { "gal_02", 4080.6, 3403.5, 10.7, 4078.2, 3402.8, 13.1, 4068.2, 3399.9, 10.5 },
    { "gal_03", 4069.1, 3400.1, 10.7, 4066.7, 3399.4, 13.1, 4056.6, 3396.5, 10.5 },
    { "gal_04", 4057.6, 3396.8, 10.7, 4055.2, 3396.1, 13.1, 4045.1, 3393.1, 10.5 },
    { "gal_05", 4046.1, 3393.4, 10.7, 4043.7, 3392.7, 13.1, 4033.6, 3389.8, 10.5 },
    { "gal_06", 4034.6, 3390.0, 10.7, 4032.2, 3389.3, 13.1, 4022.1, 3386.4, 10.5 },
    { "gal_07", 4023.1, 3386.7, 10.7, 4020.7, 3386.0, 13.1, 4010.6, 3383.0, 10.5 },
    { "gal_08", 4011.5, 3383.3, 10.7, 4009.1, 3382.6, 13.1, 3999.1, 3379.7, 10.5 },
    { "gal_09", 4000.0, 3379.9, 10.7, 3997.6, 3379.2, 13.1, 3987.5, 3376.3, 10.5 },
    { "gal_10", 3988.5, 3376.6, 10.7, 3986.1, 3375.9, 13.1, 3976.0, 3372.9, 10.5 },
    { "gal_11", 3977.0, 3373.2, 10.7, 3974.6, 3372.5, 13.1, 3964.5, 3369.6, 10.5 },
    { "gal_12", 3965.5, 3369.8, 10.7, 3963.1, 3369.1, 13.1, 3953.0, 3366.2, 10.5 },
    { "gal_13", 3953.9, 3366.5, 10.7, 3951.5, 3365.8, 13.1, 3941.5, 3362.8, 10.5 },
    { "gal_14", 3942.4, 3363.1, 10.7, 3940.0, 3362.4, 13.1, 3929.9, 3359.5, 10.5 },
    { "gal_15", 3930.9, 3359.7, 10.7, 3928.5, 3359.0, 13.1, 3918.4, 3356.1, 10.5 },
}
local WAIT = 1200 -- ticks at each place
local t, i, cam = 0, 0, nil
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("tour: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
vise.on_tick(function()
    t += 1
    if i > #P then return end
    local k = t % WAIT
    if k == 1 then
        i += 1
        local p = P[i]
        if not p then call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, false, 0, true, false, 0) vise.log("tour: end") return end
        call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 12, 0, 0, true)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", call("PLAYER::PLAYER_PED_ID", "->h"), p[2], p[3], p[4], false, false, false, 0.0)
        cam = cam or call("CAMERA::CREATE_CAMERA", "u32,b->i32", 0x19286A9, true)
        call("CAMERA::SET_CAM_COORD", "i32,v3,b->", cam, p[5], p[6], p[7], false)
        call("CAMERA::POINT_CAM_AT_COORD", "i32,v3->", cam, p[8], p[9], p[10])
        call("CAMERA::SET_CAM_FOV", "i32,f32->", cam, 60.0)
        call("CAMERA::SET_CAM_ACTIVE", "i32,b->", cam, true)
        call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", true, false, 0, true, false, 0)
    elseif k == WAIT - 700 and P[i] then vise.log("tour: ready " .. P[i][1]) end
end)
vise.on_unload(function() call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, false, 0, true, false, 0) if cam then call("CAMERA::DESTROY_CAM", "i32,b->", cam, false) end end)
