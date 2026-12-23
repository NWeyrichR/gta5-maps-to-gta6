#!/bin/bash
# views.sh name hour "x y z heading pitch" ...: own camera at each point (heading in degrees: 0 north, 90 west), one picture each: out/look/<name><n>.jpg
V="/c/Users/nic/Desktop/vodka v0.4.13"; cd /d/SANDY; name=$1; hour=$2; shift 2; id=$RANDOM
H=$(grep -o "DEFAULT_CAM_HASH = [^ ]*" "$V/scripts/examples/freecam.luau" | sed 's/.*= //'); O=$(grep -o "ROT_ORDER_ZYX = [^ ]*" "$V/scripts/examples/freecam.luau" | sed 's/.*= //')
T=""; for v in "$@"; do T="$T { $(echo $v | sed 's/ /, /g') },"; done
sed -e "s/@H/$H/;s/@O/$O/;s/@T/$T/;s/@h/$hour/;s/@id/$id/" > "$V/scripts/vc2vi_view.luau" <<'L'
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local VW = { @T }
local i, t, cam, t0 = 1, 0, nil, 0
local function ms() local _, v = call("MISC::GET_GAME_TIMER", "->i32") return v end
vise.on_tick(function()
    t += 1
    if i > #VW + 1 then return end
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32->", @h, 0, 0)
    if t == 1 then call("MISC::SET_WEATHER_TYPE_NOW_PERSIST", "str->", "EXTRASUNNY") end -- WEATHER
    if i > #VW then
        if ms() - t0 > 4500 then
            call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, false, 0, true, false, 0)
            call("CAMERA::DESTROY_CAM", "i32,b->", cam, true)
            i += 1
        end
        return
    end
    local v = VW[i]
    if t0 == 0 then
        t0 = ms()
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, v[1], v[2], v[3] + 3.0, false, false, false, 0.0)
        local ok
        ok, cam = call("CAMERA::CREATE_CAMERA_WITH_PARAMS", "u32,v3,v3,f32,b,i32->i32", @H, v[1], v[2], v[3], math.rad(v[5]), 0.0, math.rad(v[4]), 55.0, true, @O)
        call("CAMERA::SET_CAM_ACTIVE", "i32,b->", cam, true)
        call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", true, false, 0, true, false, 0)
    end
    if ms() - t0 > (v[6] or 6000) then
        vise.log("vc2vi_view: @id " .. i .. " ready")
        i += 1
        t0 = ms()
        if VW[i] then t0 = -1 end
    elseif t0 == -1 then
        t0 = 0
    end
end)
L
python - "$V/scripts/vc2vi_view.luau" <<'P'
import sys;p=sys.argv[1];s=open(p).read()
# give each picture time to be taken before the camera moves
s=s.replace('        if VW[i] then t0 = -1 end\n    elseif t0 == -1 then\n        t0 = 0\n    end','        wait = VW[i] and ms() + 4200 or nil\n    end').replace('    local v = VW[i]\n','    local v = VW[i]\n    if wait then if ms() < wait then return end wait = nil t0 = 0 end\n',1).replace('local i, t, cam','local wait = nil\nlocal i, t, cam')
open(p,'w').write(s)
P
k=0; for v in "$@"; do k=$((k+1)); for w in $(seq 90); do grep -q "vc2vi_view: $id $k ready" "$V/vise.log" && break; sleep 0.2; done; pwsh -NoProfile -File tools/game.ps1 shot D:/SANDY/out/look/$name$k.jpg >/dev/null; done; sleep 3; rm -f "$V/scripts/vc2vi_view.luau"
