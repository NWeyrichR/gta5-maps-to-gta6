"""Find functions referencing a string (lea rip-rel) and direct callers of a function.
Usage: callers.py exe str:<text> | fn:<rva>"""
import re, struct, sys
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from dis_at import sections

d = open(sys.argv[1], "rb").read()
base, secs = sections(d)
text = next(s for s in secs if s[0] == ".text"); _, tva, tvs, traw, trs = text
t = d[traw:traw + trs]

def off2rva(o):
    for n, va, vs, raw, rs in secs:
        if raw <= o < raw + rs:
            return va + o - raw

def func_start(rva):
    i = rva - tva
    while i > 0:
        if t[i - 1] in (0xCC, 0xC3) and t[i] != 0xCC:
            return tva + i
        i -= 1

for arg in sys.argv[2:]:
    kind, val = arg.split(":", 1)
    if kind == "str":
        o = d.find(val.encode())
        target = off2rva(o)
        for m in re.finditer(rb"[\x48\x4c]\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]", t):
            i = m.start()
            if tva + i + 7 + struct.unpack_from("<i", t, i + 3)[0] == target:
                print(f"{val!r} ref {tva + i:#x} in func {func_start(tva + i):#x}")
    else:
        target = int(val, 0)
        out = []
        for m in re.finditer(rb"[\xe8\xe9]", t):
            i = m.start()
            if i + 5 <= len(t) and tva + i + 5 + struct.unpack_from("<i", t, i + 1)[0] == target:
                out.append(f"{tva + i:#x}(f {func_start(tva + i):#x})")
        print(f"callers of {target:#x}: {len(out)}", out[:40])
