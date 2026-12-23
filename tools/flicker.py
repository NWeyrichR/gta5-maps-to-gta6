"""flicker.py: looks for lamp flicker. Holds a camera near a street lamp at night, then moves it to and from the lamp,
samples the picture as fast as the desktop allows and counts samples that jump away from both sides and come back."""
import ctypes as C, re, statistics as S, sys, time
from ctypes import wintypes as W
V = "C:/Users/nic/Desktop/vodka v0.4.13"; SECS = 12
LUA = r'''
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local t0, cam, phase = nil, nil, 0
local function put(y, z) call("CAMERA::SET_CAM_COORD", "i32,v3->", cam, 2415.6, y, z) end
vise.on_tick(function()
    if phase > 2 then return end
    local _, now = call("MISC::GET_GAME_TIMER", "->i32")
    local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
    call("CLOCK::SET_CLOCK_TIME", "i32,i32,i32->", 23, 0, 0)
    if not t0 then
        t0 = now
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, 2412.0, 4570.0, 92.0, false, false, false, 0.0)
        local _, c = call("CAMERA::CREATE_CAMERA_WITH_PARAMS", "u32,v3,v3,f32,b,i32->i32", @H, 2415.6, 4600.0, 87.0, math.rad(0), 0.0, 0.0, 55.0, true, @O)
        cam = c
        call("CAMERA::SET_CAM_ACTIVE", "i32,b->", cam, true)
        call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", true, false, 0, true, false, 0)
    end
    local s = (now - t0) / 1000 - 8
    if s > 0 and phase == 0 then phase = 1 vise.log("flicker @id still") end
    if s > @S and phase == 1 then phase = 2 vise.log("flicker @id moving") end
    if phase == 2 then
        local ok, e = call("CAMERA::SET_CAM_COORD", "i32,v3->", cam, 2415.6, 4592.0 + 8 * math.cos((s - @S) * math.pi / 3), 87.0)
        if not ok then vise.log("flicker @id error " .. tostring(e)) phase = 3 end
    end
    if s > 2 * @S + 1 then
        phase = 3
        call("CAMERA::RENDER_SCRIPT_CAMS", "b,b,i32,b,b,i32->", false, false, 0, true, false, 0)
        call("CAMERA::DESTROY_CAM", "i32,b->", cam, true)
        call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, false)
        vise.log("flicker @id end")
    end
end)
'''
u, g = C.windll.user32, C.windll.gdi32; u.SetProcessDPIAware()
for f in (u.GetDC, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject): f.restype = C.c_void_p
def window():
    found = []
    @C.WINFUNCTYPE(C.c_bool, W.HWND, W.LPARAM)
    def each(h, _):
        b = C.create_unicode_buffer(200); u.GetWindowTextW(h, b, 200)
        if u.IsWindowVisible(h) and "| VODKA" in b.value: found.append(h)
        return True
    u.EnumWindows(each, 0); r = W.RECT(); u.GetWindowRect(W.HWND(found[0]), C.byref(r)); return r
r = window(); w, h = r.right - r.left, r.bottom - r.top; N = 32
scr = C.c_void_p(u.GetDC(None)); mem = C.c_void_p(g.CreateCompatibleDC(scr)); bmp = C.c_void_p(g.CreateCompatibleBitmap(scr, N, N)); g.SelectObject(mem, bmp); buf = C.create_string_buffer(N * N * 4)
g.SetStretchBltMode(mem, 3)
def sample():  # mean brightness of the lit road: lower half, middle
    g.StretchBlt(mem, 0, 0, N, N, scr, r.left + w // 4, r.top + h * 6 // 10, w // 2, h * 3 // 10, 0x00CC0020)
    g.GetBitmapBits(bmp, len(buf), buf); b = buf.raw; return (sum(b[1::4]) + sum(b[2::4])) / (2 * N * N)
ex = open(V + "/scripts/examples/freecam.luau").read(); num = lambda k: re.search(k + r" = (\S+)", ex)[1]; id = str(int(time.time()) % 100000)
p = V + "/scripts/vc2vi_view.luau"; open(p, "w").write(LUA.replace("@H", num("DEFAULT_CAM_HASH")).replace("@O", num("ROT_ORDER_ZYX")).replace("@id", id).replace("@S", str(SECS)))
def wait(what, t=30):
    end = time.time() + t
    while time.time() < end:
        s = open(V + "/vise.log", encoding="utf-8", errors="replace").read()
        if f"flicker {id} error" in s: sys.exit(s[s.index(f"flicker {id} error"):][:300])
        if f"flicker {id} {what}" in s: return
        time.sleep(.1)
    sys.exit("no '" + what + "' in vise.log")
try:
    for phase in ("still", "moving"):
        wait(phase); a = []; end = time.time() + SECS - 1
        while time.time() < end: a.append((time.time(), sample())); time.sleep(.002)
        d = [a[0]] + [y for x, y in zip(a, a[1:]) if y[1] != x[1]]; v = [x for _, x in d]; m = S.median(v); hits = []
        for i in range(3, len(v) - 3):
            b, c = S.median(v[i - 3:i]), S.median(v[i + 1:i + 4]); lo, hi = min(b, c), max(b, c); lim = max(1.5, .06 * m)
            if v[i] < lo - lim or v[i] > hi + lim: hits.append((round(d[i][0] - a[0][0], 2), round(v[i] / ((b + c) / 2), 2)))
        print(f"{phase}: {len(a)} samples, {len(v)} different pictures, brightness {min(v):.1f}..{max(v):.1f} median {m:.1f}, jumps {len(hits)}", hits[:14], flush=True)
    wait("end")
finally:
    import os; os.path.exists(p) and os.remove(p)
