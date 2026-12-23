"""Find RIP-relative references (lea/mov) to file offsets in the exe and disassemble around them.
Usage: xref.py exe fileoff [fileoff...]"""
import re
import struct
import sys

import capstone

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from dis_at import sections, off_to_rva  # noqa: E402


def main():
    data = open(sys.argv[1], "rb").read()
    base, secs = sections(data)
    text = next(s for s in secs if s[0] == ".text")
    _, tva, tvs, traw, trs = text
    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
    for a in sys.argv[2:]:
        target = off_to_rva(secs, int(a, 0))
        print(f"##### target rva 0x{target:x}")
        found = 0
        # lea/mov reg, [rip+disp32]: REX 8D/8B modrm(xx000101 pattern: mod=00 rm=101)
        for m in re.finditer(rb"[\x48\x4c][\x8d\x8b][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]", data[traw:traw + trs]):
            i = m.start()
            disp = struct.unpack_from("<i", data, traw + i + 3)[0]
            rva = tva + i
            if rva + 7 + disp == target:
                found += 1
                start = traw + i - 0x60
                print(f"--- ref at rva 0x{rva:x}")
                for ins in md.disasm(data[start:traw + i + 0x80], base + rva - 0x60):
                    mark = " <==" if ins.address - base == rva else ""
                    print(f"  {ins.address - base:08x}: {ins.mnemonic} {ins.op_str}{mark}")
                if found >= 3:
                    break
        print("refs:", found)


if __name__ == "__main__":
    main()
