"""Waits for the game to crash and prints where: address, registers, code and return addresses on the stack. Our own process, offline.
Usage: catch.py seconds"""
import ctypes as C, struct, sys, time
from ctypes import wintypes as W
sys.path.insert(0, 'D:/SANDY/tools')
from gmem import Game
k = C.WinDLL('kernel32', use_last_error=True)
for n in ('OpenThread',): getattr(k, n).restype = W.HANDLE
end = time.time() + float(sys.argv[1]); g = None
while time.time() < end and not g:
    try: g = Game(); g = g if getattr(g, 'base', 0) else None
    except Exception: g = None; time.sleep(1)
if not g: sys.exit('no game')
k.GetProcessId.argtypes = [W.HANDLE]; pid = k.GetProcessId(g.h)
if not k.DebugActiveProcess(pid): sys.exit(f'attach failed {C.get_last_error()}')
k.DebugSetProcessKillOnExit(False); ev = (C.c_ubyte * 256)(); print('attached', pid, flush=True)
k.WaitForDebugEvent.argtypes = [C.c_void_p, W.DWORD]; k.ContinueDebugEvent.argtypes = [W.DWORD, W.DWORD, W.DWORD]
k.GetThreadContext.argtypes = [W.HANDLE, C.c_void_p]; seen = {}
def where(a): return f'img+{a - g.base:x}' if g.base <= a < g.end else hex(a)
def x_dump(v): return v & 0xfff == 0x2f0  # the DIST table of our own file
def report(tid, code, addr, first, info):
    print(f'{"first" if first else "LAST"} chance {code:08x} at {where(addr)} access {[hex(x) for x in info]}', flush=True)
    h = k.OpenThread(0x1FFFFF, False, tid); raw = C.create_string_buffer(1232 + 16); p = (C.addressof(raw) + 15) & ~15; C.memmove(p + 0x30, struct.pack('<I', 0x100003), 4)
    if k.GetThreadContext(h, p):
        r = struct.unpack('<17Q', C.string_at(p + 0x78, 136)); names = 'rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15 rip'.split()
        print('  ' + ' '.join(f'{n}={where(v)}' for n, v in zip(names, r)))
        t = g.q(g.base + 0x8982228); print('  tables', hex(t), 'pairs', (g.rd(g.q(g.base + 0x8982248), 80) or b'').hex(' ', 2)) if not first else None
        for n, v in zip(names, r):
            m = g.rd(v, 320) if n in ('r12', 'rsi', 'rbx') and not first else None
            if m: print('  ' + n + ''.join(f'\n    +{o:03x} ' + ' '.join(where(q) for q in struct.unpack_from('<4Q', m, o)) for o in range(0, 320, 32)))
        if not first or x_dump(r[12]):
            pg = g.rd(r[12] - 0x2f0, 15744)
            if pg: open('D:/SANDY/out/crash_page.bin', 'wb').write(pg); print('  page saved')
        s = g.rd(r[4], 4096) or b''; print('  stack', [where(v) for v in struct.unpack(f'<{len(s) // 8}Q', s) if g.base <= v < g.base + 0x5f40000][:30], flush=True)
while time.time() < end:
    if not k.WaitForDebugEvent(ev, 500): continue
    b = bytes(ev); code, p, t = struct.unpack_from('<3I', b); go = 0x10002
    if code == 1:
        x, fl, _, addr, n = struct.unpack_from('<IIQQI', b, 16); info = struct.unpack_from('<2Q', b, 48); first = struct.unpack_from('<I', b, 16 + 152)[0]
        if x not in (0x80000003, 0x80000004, 0x406D1388, 0xE06D7363): 
            go = 0x80010001; key = (addr, first); seen[key] = seen.get(key, 0) + 1
            if seen[key] == 1 and len(seen) < 25: report(t, x, addr, first, info)
        elif x == 0x80000003 and seen.get('bp', 0): go = 0x80010001; report(t, x, addr, first, info)
        else:
            if x == 0x80000003: seen['bp'] = 1
            elif x == 0xE06D7363: go = 0x80010001
    elif code == 5: print('process ended, code %x' % struct.unpack_from('<I', b, 16)[0], flush=True); k.ContinueDebugEvent(p, t, go); break
    k.ContinueDebugEvent(p, t, go)
else: k.DebugActiveProcessStop(pid); print('time over, detached')
