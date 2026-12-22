"""Parse a PRD0 type-0x7a meta resource (system page bytes) into struct schemas and instance blocks."""
import struct
import sys
from pathlib import Path

KNOWN = {0xd3593fa6: "CMapData", 0xd98bb561: "CMapTypes", 0xce501483: "CEntityDef", 0x82d6fc83: "CBaseArchetypeDef",
         0xf14a15be: "rage__fwInstancedMapData", 0x10506455: "CMloArchetypeDef", 0x09cc28be: "CMloInstanceDef",
         0xba049770: "rage__fwPropInstanceListDef", 0x7c475b5d: "rage__fwGrassInstanceListDef"}


class Meta:
    def __init__(self, sysb, gfx=b""):
        self.sys = sysb
        self.gfx = gfx
        assert sysb[0x10:0x15] == b"0DRP\x7a", "not a meta resource"
        self.n_roots = struct.unpack_from("<I", sysb, 0x20)[0]
        self.p_struct, self.p_enum, self.p_inst = struct.unpack_from("<QQQ", sysb, 0x28)
        self.n_struct, self.n_enum, self.n_inst = struct.unpack_from("<HHH", sysb, 0x48)
        self.structs = {}
        o = self.off(self.p_struct)
        for i in range(self.n_struct):
            h, sig, flags, _z, pm, size, _z2, nm = struct.unpack_from("<IIIIQIHH", sysb, o + 32 * i)
            members = []
            mo = self.off(pm)
            for j in range(nm):
                fh, foff, ftype, fsub, fref, fextra = struct.unpack_from("<IIBBHI", sysb, mo + 16 * j)
                members.append({"hash": fh, "offset": foff, "type": ftype, "sub": fsub, "ref": fref, "extra": fextra})
            self.structs[h] = {"index": i, "sig": sig, "flags": flags, "size": size, "members": members}
        self.blocks = []
        o = self.off(self.p_inst)
        for i in range(self.n_inst):
            h, size, ptr = struct.unpack_from("<IIQ", sysb, o + 16 * i)
            self.blocks.append({"hash": h, "size": size, "ptr": ptr})

    def off(self, ptr):
        assert ptr >> 28 == 5, hex(ptr)
        return ptr & 0xFFFFFFF

    def data(self, ptr, size):
        if ptr >> 28 == 5:
            o = ptr & 0xFFFFFFF
            return self.sys[o:o + size]
        if ptr >> 28 == 6:
            o = ptr & 0xFFFFFFF
            return self.gfx[o:o + size]
        raise ValueError(hex(ptr))

    def name(self, h):
        return KNOWN.get(h, f"{h:08x}")

    def entities(self):
        out = []
        for b in self.blocks:
            if b["hash"] != 0xCE501483:
                continue
            raw = self.data(b["ptr"], b["size"])
            for i in range(len(raw) // 0x90):
                e = raw[i * 0x90:(i + 1) * 0x90]
                q = struct.unpack_from("<4f", e, 0x10)
                pos = struct.unpack_from("<3f", e, 0x38)
                arch, flags = struct.unpack_from("<II", e, 0x44)
                sxy, sz = struct.unpack_from("<ff", e, 0x54)
                out.append({"arch": arch, "pos": pos, "quat_inv": q, "flags": flags, "scale": (sxy, sz)})
        return out


def main():
    p = Path(sys.argv[1])
    sysb = p.read_bytes()
    m = Meta(sysb)
    print(f"roots={m.n_roots} structs={m.n_struct} enums={m.n_enum} blocks={m.n_inst}")
    for h, s in m.structs.items():
        print(f"  struct {m.name(h)} size=0x{s['size']:x} members={len(s['members'])}")
    for b in m.blocks:
        print(f"  block {m.name(b['hash'])} size={b['size']} ptr=0x{b['ptr']:x}")
    for e in m.entities()[:20]:
        print("  ent", f"{e['arch']:08x}", [round(v, 2) for v in e["pos"]], [round(v, 3) for v in e["quat_inv"]], hex(e["flags"]))


if __name__ == "__main__":
    main()
