-- Photo tour: the player is put near a place, a camera of its own looks at it, and the log says when the picture can be taken.
-- name, player x y z, camera x y z, target x y z
local P = {
    { "wire_town", 4262, 3816, 12, 4205, 3805, 9, 4212, 3838, 16 },
    { "wire_close", 4262, 3816, 12, 4213, 3832, 16.5, 4234, 3852, 11.5 },
    { "asphalt_a", 4262, 3816, 12, 4250, 3800, 14, 4262, 3818, 3 },
    { "asphalt_b", 4372, 3942, 12, 4360, 3926, 14, 4372, 3944, 3 },
    { "wire_yard", 4372, 3942, 12, 4376, 3930, 8, 4350, 3940, 12 },
    { "wire_west", 3747, 3818, 16, 3762, 3822, 8, 3714, 3816, 14 },
    { "paleto", 2153, 6481, 45, 2185, 6490, 40, 2160, 6458, 41 },
    { "paleto_road", 1974, 6187, 50, 1960, 6172, 50, 1980, 6195, 32 },
    { "chiliad", 2925, 5770, 780, 2900, 5745, 790, 2935, 5785, 765 },
}
local WAIT = 1500 -- ticks at each place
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
