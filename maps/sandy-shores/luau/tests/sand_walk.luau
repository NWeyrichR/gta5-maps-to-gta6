-- Does the ground keep footprints? The player walks 12 m over sinking sand (DEFORM_SAND_DRY); a low camera looks along the trail before and after.
local A, B = { 4385, 3553, 13.5 }, { 4397, 3563, 13.5 }
local WALK = "0x" .. "FFFFFFFF" .. "3F800000"
local t, cam = 0, nil
local function call(f, s, ...) local r = table.pack(pcall(vise.native.call, f, s, ...)) if not r[1] then vise.log("tour: " .. f .. ": " .. tostring(r[2])) return nil end return table.unpack(r, 2, r.n) end
local function me() return call("PLAYER::PLAYER_PED_ID", "->h") end
vise.on_tick(function()
    t += 1
    if t == 1 then
        call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32,b->", 9, 0, 0, true)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me(), A[1], A[2], A[3], false, false, false, 0.0)
    elseif t == 500 then
        local x, y, z = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me(), true)
        vise.log(string.format("tour: stands at %.2f %.2f %.2f", x, y, z))
        cam = call("CAMERA::CREATE_CAMERA", "u32,b->i32", 0x19286A9, true)
        call("CAMERA::SET_CAM_COORD", "i32,v3,b->", cam, x - 1.5, y - 1.5, z + .7, false)
        call("CAMERA::POINT_CAM_AT_COORD", "i32,v3->", cam, x + 3, y + 2.5, z - 1.0)
        call("CAMERA::SET_CAM_FOV", "i32,f32->", cam, 55.0)
        call("CAMERA::SET_CAM_ACTIVE", "i32,b->", cam, true)
        call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", true, false, 0, true, false, 0)
    elseif t == 600 then vise.log("tour: ready sand_0")
    elseif t == 900 then call("TASK::TASK_GO_STRAIGHT_TO_COORD", "h,v3,u64,u64,u64,u64,u64,u64,u64,u64->", me(), B[1], B[2], B[3], WALK, "0x0", "0x0", "0x0", "0x0", "0x0", "0x0", "0x0")
    elseif t == 1500 then vise.log("tour: ready sand_1")
    elseif t == 1800 then vise.log("tour: end") end
end)
vise.on_unload(function() call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, false, 0, true, false, 0) if cam then call("CAMERA::DESTROY_CAM", "i32,b->", cam, false) end end)
