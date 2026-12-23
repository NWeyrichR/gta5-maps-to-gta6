"""disk_bench.py: compares map loading between disks.
  prepare        installs a test copy of the probe that times every piece, plus a script that crosses the island at 70 m/s
  cold           drops the map files from the Windows file cache (run with the game closed)
  report [log]   prints the numbers from vise.log
  restore        puts the normal probe back"""
import ctypes as C, os, re, shutil, statistics as S, sys
V = "C:/Users/nic/Desktop/vodka v0.4.13"; SRC = "D:/VC2VI/out/phase1/vc2vi_probe.luau"; P = V + "/scripts/vc2vi_probe.luau"; T = V + "/scripts/vc2vi_view.luau"
DRIVE = r'''
local function call(fn, sig, ...) return pcall(vise.native.call, fn, sig, ...) end
local A, B, SPEED = { 2400.0, 4600.0 }, { 4500.0, 4200.0 }, 70.0
local len = math.sqrt((B[1] - A[1]) ^ 2 + (B[2] - A[2]) ^ 2)
local t0, done, ready = nil, false, nil
vise.on_tick(function()
    if done then return end
    local _, now = call("MISC::GET_GAME_TIMER", "->i32")
    if not _G_BENCH_DUMMY then
        local _, me = call("PLAYER::PLAYER_PED_ID", "->h")
        local _, x, y = call("ENTITY::GET_ENTITY_COORDS", "h,b->v3", me, true)
        if not x or x < 1500 or y < 3000 then return end
        ready = ready or now
        if now - ready < 60000 then return end -- the first load is over by then
        if not t0 then t0 = now vise.log("bench drive start") call("ENTITY::FREEZE_ENTITY_POSITION", "h,b->", me, true) end
        local s = (now - t0) / 1000 - 6 -- 6 s at the start point
        local k = math.clamp(s * SPEED / len, 0, 1)
        call("ENTITY::SET_ENTITY_COORDS_NO_OFFSET", "h,v3,b,b,b,f32->", me, A[1] + (B[1] - A[1]) * k, A[2] + (B[2] - A[2]) * k, 130.0, false, false, false, 0.0)
        if s * SPEED > len + 6 * SPEED then done = true vise.log("bench drive end") end
    end
end)
'''
def files(): return [e.path for e in os.scandir(V + "/mods/stream/vc2vi") if e.is_file()]
def prepare():
    t = open(SRC, "rb").read().decode("cp1252")
    def r(a, b):
        nonlocal t
        assert t.count(a) == 1, a; t = t.replace(a, b)
    r('''        if ok then
            if gap <= 0 and #waiting''', '''        if ok and not p.got then
            p.got = true
            local _, now = call("MISC::GET_GAME_TIMER", "->i32")
            local d = math.sqrt((p.x - (me_x or 0)) ^ 2 + (p.y - (me_y or 0)) ^ 2)
            log("bench piece %s %s %d ms, %.0f m away", p.name, p.hd and "full" or "simple", now - p.t0, d)
        end
        if ok then
            if gap <= 0 and #waiting''')
    r('            best.state, best.at = "load", stk\n', '            best.state, best.at, best.got = "load", stk, nil\n            local _, now = call("MISC::GET_GAME_TIMER", "->i32") best.t0 = now\n')
    r('    if stk % 300 == 0 then\n        local hd, si', '''    if stk % 15 == 0 and me_x then -- full tiles missing close to the player
        local miss = 0
        for _, p in ipairs(pieces) do if p.hd and not p.h and (p.x - me_x) ^ 2 + (p.y - me_y) ^ 2 < 250 ^ 2 then miss += 1 end end
        local _, now = call("MISC::GET_GAME_TIMER", "->i32")
        log("bench near %d at %d ms", miss, now)
    end
    if stk % 300 == 0 then
        local hd, si''')
    open(P, "wb").write(t.encode("cp1252")); open(T, "w").write(DRIVE.replace("if not _G_BENCH_DUMMY then", "do")); print("prepared")
def cold():
    k = C.WinDLL("kernel32", use_last_error=True); k.CreateFileW.restype = C.c_void_p; bad = 0
    for f in files():  # opening a file unbuffered makes Windows forget its cached pages
        h = k.CreateFileW(f, 0x80000000, 7, None, 3, 0x20000000, None)
        if h in (None, C.c_void_p(-1).value): bad += 1
        else: k.CloseHandle(C.c_void_p(h))
    print("cache dropped for", len(files()) - bad, "files,", bad, "failed")
def report(log=V + "/vise.log"):
    s = open(log, encoding="utf-8", errors="replace").read(); cut = s.find("bench drive start"); end = s.find("bench drive end")
    for name, t in (("first load", s[:cut]), ("crossing", s[cut:end])):
        for kind in ("full", "simple"):
            a = sorted(int(x) for x in re.findall(rf"bench piece \S+ {kind} (\d+) ms", t))
            if a: print(f"{name:10} {kind:6} {len(a):3} pieces: median {S.median(a):.0f} ms, 95% {a[int(len(a) * .95)]} ms, worst {a[-1]} ms")
        n = [(int(a), int(b)) for a, b in re.findall(r"bench near (\d+) at (\d+) ms", t)]
        if n:
            full = next((b - n[0][1] for i, (a, b) in enumerate(n) if a == 0), None); print(f"{name:10} full tiles missing within 250 m: {sum(a > 0 for a, _ in n)} of {len(n)} looks, most {max(a for a, _ in n)}; first complete after {full} ms")
    print("not loaded:", s.count("not loaded, again"), " hitches:", len(re.findall("perf hitch: severe", s[cut:end])), " bare ground:", re.findall(r"over missing ground (\d+)", s[cut:end]), " finished:", end > 0)
if __name__ == "__main__":
    c = sys.argv[1]
    if c == "restore": shutil.copyfile(SRC, P); os.path.exists(T) and os.remove(T); print("restored")
    else: {"prepare": prepare, "cold": cold, "report": report}[c](*sys.argv[2:])
