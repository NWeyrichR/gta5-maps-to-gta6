-- Photo tour: the player is put near a place, a camera of its own looks at it, and the log says when the picture can be taken.
-- name, player x y z, camera x y z, target x y z
local P = {
    { "fix_first", 4381.5, 3933, 2.2, 4382.5, 3930.5, 3.0, 4380.5, 3939.8, 1.9 }, -- the first place is still loading: not to be judged
    { "fix_flowers", 4381.5, 3933, 2.2, 4382.5, 3930.5, 3.0, 4380.5, 3939.8, 1.9 },
    { "fix_street", 4366, 3956, 4, 4370.7, 3960.6, 4.9, 4379.7, 3969.6, 2.0 },
    { "fix_desert", 4111, 3570, 9, 4104, 3572, 9.2, 4116, 3580, 7.0 },
    { "fix_trailer", 4235, 4088, 4, 4231, 4085, 4.2, 4237, 4094, 2.6 },
    { "fix_fence", 4371, 3949, 3.2, 4368, 3946, 3.6, 4378, 3956, 1.5 },
    { "fix_wall", 4277, 3867, 4, 4279, 3871, 3.0, 4286, 3876, 2.6 },
}
local WAIT = 900 -- ticks at each place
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
    elseif k == WAIT - 400 and P[i] then vise.log("tour: ready " .. P[i][1]) end
end)
vise.on_unload(function() call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, false, 0, true, false, 0) if cam then call("CAMERA::DESTROY_CAM", "i32,b->", cam, false) end end)
