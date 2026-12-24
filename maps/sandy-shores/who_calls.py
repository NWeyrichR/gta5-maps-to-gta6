"""who_calls.py rva[,rva ...] seconds [most]  (up to 4; w<address> = whoever writes these 4 bytes): every way the running game gets to an address: return addresses on the stack, counted. Hardware breakpoint in every thread, removed at the end; nothing is written to the game's code."""
import ctypes as C, struct, sys, time, collections
from ctypes import wintypes as W
sys.path.insert(0, 'D:/SANDY/tools')
from gmem import Game
k = C.WinDLL('kernel32', use_last_error=True); g = Game(); A = [(int(q[1:], 16), 1) if q[0] == 'w' else (g.base + int(q, 16), 0) for q in sys.argv[1].split(',')]; end = time.time() + float(sys.argv[2]); most = int(sys.argv[3]) if len(sys.argv) > 3 else 400
k.GetProcessId.argtypes = [W.HANDLE]; pid = k.GetProcessId(g.h); k.OpenThread.restype = W.HANDLE
for n in ('GetThreadContext', 'SetThreadContext'): getattr(k, n).argtypes = [W.HANDLE, C.c_void_p]
k.WaitForDebugEvent.argtypes = [C.c_void_p, W.DWORD]; k.ContinueDebugEvent.argtypes = [W.DWORD, W.DWORD, W.DWORD]
import os
FOLLOW = os.environ.get('FOLLOW', '').split(':') if os.environ.get('FOLLOW') else None; seen = []
DUMP = os.environ.get('DUMP', '').split(':') if os.environ.get('DUMP') else None
raw = C.create_string_buffer(1232 + 16); p = (C.addressof(raw) + 15) & ~15; T = {}; OK = collections.Counter(); X = collections.Counter()
def ctx(h, flags): C.memmove(p + 0x30, struct.pack('<I', flags), 4); return k.GetThreadContext(h, p)
def arm(h, on):
    if ctx(h, 0x100010):
        C.memmove(p + 0x48, struct.pack('<4Q', *([a for a, _ in A] + [0] * (4 - len(A)) if on else [0] * 4)), 32); C.memmove(p + 0x68, struct.pack('<QQ', 0, sum(1 << 2 * i | (0xD << 16 + 4 * i if w else 0) for i, (_, w) in enumerate(A)) if on else 0), 16); OK[on] += bool(k.SetThreadContext(h, p))
    else: OK['no'] += 1
if not k.DebugActiveProcess(pid): sys.exit(f'attach failed {C.get_last_error()}')
k.DebugSetProcessKillOnExit(False); ev = (C.c_ubyte * 256)(); S = collections.Counter(); R = {}; hits = 0; last = None
try:
    while time.time() < end and hits < most:
        if not k.WaitForDebugEvent(ev, 200): continue
        code, epid, tid = struct.unpack_from('<III', bytes(ev), 0); go = 0x10002
        if code in (2, 3):
            h = k.OpenThread(0x1FFFFF, False, tid); T[tid] = h; arm(h, True)
        elif code == 4: T.pop(tid, None)
        elif code == 1:
            x, = struct.unpack_from('<I', bytes(ev), 16); addr, = struct.unpack_from('<Q', bytes(ev), 32); go = 0x80010001; X[hex(x)] += 1
            if x == 0x80000003: go = 0x10002
            elif x == 0x80000004 and FOLLOW and addr == A[0][0]:   # FOLLOW=rbx:10:1733d60:1733dff  the first call that comes from there gives the address (register + offset); from then on: who writes it
                go = 0x10002; h = T.get(tid) or k.OpenThread(0x1FFFFF, False, tid); ctx(h, 0x100013)
                r = dict(zip('rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15'.split(), struct.unpack('<16Q', C.string_at(p + 0x78, 128)))); st = g.rd(r['rsp'], 0x600) or b''
                C.memmove(p + 0x44, struct.pack('<I', struct.unpack('<I', C.string_at(p + 0x44, 4))[0] | 0x10000), 4); C.memmove(p + 0x30, struct.pack('<I', 0x100001), 4); k.SetThreadContext(h, p)
                lo, hi = (g.base + int(q, 16) for q in FOLLOW[2:4])
                if any(lo <= q <= hi for q in struct.unpack(f'<{len(st) // 8}Q', st)):
                    w = r[FOLLOW[0]] + int(FOLLOW[1], 16)
                    if w not in seen: seen.append(w); print('value at', hex(w), struct.unpack('<f', g.rd(w, 4))[0], 'at', round(time.time() - end, 1), flush=True)
                    if len(seen) >= int(FOLLOW[4]) or w != seen[-1]:
                        A[:] = [(q, 1) for q in seen[-4:]]
                        for q, hh in list(T.items()): k.SuspendThread(hh); arm(hh, True); k.ResumeThread(hh)
            elif x == 0x80000004:
                go = 0x10002; h = T.get(tid) or k.OpenThread(0x1FFFFF, False, tid); ctx(h, 0x100013); hits += 1; dr6, = struct.unpack('<Q', C.string_at(p + 0x68, 8))
                r = struct.unpack('<17Q', C.string_at(p + 0x78, 136)); st = g.rd(r[4], 0x900) or b''; way = []
                for q in struct.unpack(f'<{len(st) // 8}Q', st):
                    if g.base + 0x1000 <= q < g.end:
                        c = g.rd(q - 6, 6) or b'\0' * 6
                        if c[1] == 0xE8 or c[4] == 0xFF or c[3] == 0xFF or c[0] == 0xFF: way.append(f'{q - g.base:x}')
                w = f'[{addr - g.base:x}] ' + ' '.join(way[:16]); S[w] += 1; R.setdefault(w, dict(zip('rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15'.split(), map(hex, r)), xmm2=struct.unpack('<f', C.string_at(p + 0x1A0 + 32, 4))[0]))
                if DUMP and len(R[w]) < 18:   # DUMP=rdx:200 (register, bytes in hex): what the register leads to, and one step further for pointers
                    q = int(R[w][DUMP[0]], 16); b = g.rd(q, int(DUMP[1], 16)) or b''; R[w]['mem'] = [(i, v) for i, v in enumerate(struct.unpack(f'<{len(b) // 8}Q', b))]; R[w]['next'] = {i: (g.rd(v, 0x120 if i == 4 else 0x30) or b'').hex(' ', 4) for i, v in R[w]['mem'] if 0x10000000 < v < 0x7fffffffffff and v % 8 == 0}
                C.memmove(p + 0x44, struct.pack('<I', struct.unpack('<I', C.string_at(p + 0x44, 4))[0] | 0x10000), 4); C.memmove(p + 0x30, struct.pack('<I', 0x100001), 4); k.SetThreadContext(h, p)
        k.ContinueDebugEvent(epid, tid, go)
finally:
    for t, h in list(T.items()): k.SuspendThread(h); arm(h, False); k.ResumeThread(h)
    quiet = 0; stop = time.time() + 8   # what is still waiting: letting go with a step pending ends the game (it did once), and other faults must go back to it
    while quiet < 4 and time.time() < stop:
        if not k.WaitForDebugEvent(ev, 150): quiet += 1; continue
        quiet = 0; code, epid, tid = struct.unpack_from('<III', bytes(ev), 0); x, = struct.unpack_from('<I', bytes(ev), 16)
        if code in (2, 3) or x == 0x80000004: h = k.OpenThread(0x1FFFFF, False, tid); arm(h, False); k.CloseHandle(h)
        k.ContinueDebugEvent(epid, tid, 0x10002 if code != 1 or x in (0x80000003, 0x80000004) else 0x80010001)
    k.DebugActiveProcessStop(pid)
[print('value at the end', hex(q), struct.unpack('<f', g.rd(q, 4) or bytes(4))[0]) for q in seen]
print('hits', hits, 'threads', len(T), 'armed', dict(OK), 'exceptions', dict(X))
for w, n in S.most_common(12):
    print(n, w); print('   ', {a: b for a, b in R[w].items() if a in ('rcx', 'rdx', 'r8', 'r9', 'xmm2')})
    for i, v in R[w].get('mem', []): print(f'      +{i * 8:03x} {v:016x}', R[w]['next'].get(i, '')) if v else None
