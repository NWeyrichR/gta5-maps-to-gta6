"""Disassemble the game exe around given file offsets (x64). Usage: dis_at.py exe off [off...] [--before N --after N]"""
import struct
import sys

import capstone


def sections(data):
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    base = struct.unpack_from("<Q", data, pe + 24 + 24)[0]
    out = []
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        name = data[o:o + 8].rstrip(b"\0").decode(errors="replace")
        vsize, va, rsize, raw = struct.unpack_from("<IIII", data, o + 8)
        out.append((name, va, vsize, raw, rsize))
    return base, out


def off_to_rva(secs, off):
    for name, va, vs, raw, rs in secs:
        if raw <= off < raw + rs:
            return va + off - raw
    return None


def main():
    args = sys.argv[1:]
    before = after = 0x60
    if "--before" in args:
        i = args.index("--before"); before = int(args[i + 1], 0); del args[i:i + 2]
    if "--after" in args:
        i = args.index("--after"); after = int(args[i + 1], 0); del args[i:i + 2]
    data = open(args[0], "rb").read()
    base, secs = sections(data)
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    for a in args[1:]:
        if a.startswith("r"):
            rva = int(a[1:], 0)
            off = next(raw + rva - va for name, va, vs, raw, rs in secs if va <= rva < va + rs)
        else:
            off = int(a, 0)
            rva = off_to_rva(secs, off)
        print(f"===== file 0x{off:x} rva 0x{rva:x}")
        start = off - before
        for ins in md.disasm(data[start:off + after], base + rva - before):
            mark = " <==" if ins.address <= base + rva < ins.address + ins.size else ""
            print(f"  {ins.address - base:08x}: {ins.mnemonic} {ins.op_str}{mark}")


if __name__ == "__main__":
    main()
