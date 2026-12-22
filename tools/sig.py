"""sig.py: byte patterns in the running game's code, and disassembly there. sig.py d <rva hex> [bytes] | sig.py s "48 8B ?? ..." """
import sys, re, os, pickle, struct
sys.path[:0] = ['D:/VC2VI/tools', 'D:/VC2VI/pylib']
import gmem
CODE = 'D:/VC2VI/out/code.pkl'
def code(g):
    """[(rva, bytes)] of the executable parts of the image; kept on disk (same build)"""
    if os.path.exists(CODE): return pickle.load(open(CODE, 'rb'))
    pe = g.d(g.base + 0x3C); n = g.u('H', g.base + pe + 6)[0]; opt = g.u('H', g.base + pe + 20)[0]; out = []
    for i in range(n):
        h = g.rd(g.base + pe + 24 + opt + 40 * i, 40); vs, va = struct.unpack_from('<II', h, 8); fl = struct.unpack_from('<I', h, 36)[0]
        if fl & 0x20000000: out.append((va, b''.join(g.rd(g.base + va + o, min(0x10000, vs - o)) or bytes(min(0x10000, vs - o)) for o in range(0, vs, 0x10000))))
    pickle.dump(out, open(CODE, 'wb')); return out
def scan(g, pat, most=20):
    rx = re.compile(b''.join(b'.' if t.startswith('?') else re.escape(bytes([int(t, 16)])) for t in pat.split()), re.S); r = []
    for va, d in code(g):
        for m in rx.finditer(d):
            r.append(va + m.start())
            if len(r) >= most: return r
    return r
def dis(g, rva, n=0x100):
    import capstone
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    for i in md.disasm(g.rd(g.base + rva, n), rva): yield i
if __name__ == '__main__':
    g = gmem.Game()
    if sys.argv[1] == 's': print([hex(x) for x in scan(g, sys.argv[2])])
    else:
        for i in dis(g, int(sys.argv[2], 16), int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x100): print(f'{i.address:x} {i.mnemonic} {i.op_str}')
