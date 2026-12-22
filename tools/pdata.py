"""Function bounds from .pdata. Usage: pdata.py exe rva [rva...]  -> containing function start/end."""
import struct, sys, bisect
sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from dis_at import sections

def load(path):
    d = open(path, "rb").read()
    base, secs = sections(d)
    p = next(s for s in secs if s[0] == ".pdata")
    _, va, vs, raw, rs = p
    ents = sorted(struct.unpack_from("<III", d, raw + i) for i in range(0, vs - 12, 12))
    ents = [e for e in ents if e[0]]
    return d, base, secs, ents

def find(ents, rva):
    i = bisect.bisect_right([e[0] for e in ents], rva) - 1
    s, e, _ = ents[i]
    return (s, e) if s <= rva < e else None

if __name__ == "__main__":
    d, base, secs, ents = load(sys.argv[1])
    for a in sys.argv[2:]:
        r = find(ents, int(a, 0))
        print(a, "->", r and (hex(r[0]), hex(r[1])))
