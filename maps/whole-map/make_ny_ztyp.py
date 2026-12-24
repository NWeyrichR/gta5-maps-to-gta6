"""Build an add-on .ztyp with our own archetypes (one per converted drawable).

    python -I make_ny_ztyp.py template.sys out.ztyp name:drawable.zdr [name:drawable.zdr ...]

The template is a carved stock map-types page; its archetypes are renamed to unused names
(vc2vi_tNNN, still pointing at stock assets, as make_test_ztyp did) except the first N, which become
ours: name, asset = joaat(name), no texture dictionary (textures are embedded in the drawable), no
physics, and bbox / bounding sphere / LOD distance taken from the drawable itself.
Archetype layout (0xB8, GTA V CBaseArchetypeDef order): +0x08 / +0x20 mm3_64(name), +0x38 lodDist,
+0x3C flags, +0x40 bbMin, +0x4C bbMax, +0x58 bsCentre, +0x64 bsRadius, +0x70 hdTextureDist,
+0x74 txd, +0x78 name, +0x7C clip dict, +0x80 physics, +0x84 asset type (2 = drawable), +0x88 asset name.
"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from meta7a import Meta  # noqa: E402
from make_test_zmap import joaat  # noqa: E402
import zdr  # noqa: E402
from mm3 import mm3_64  # noqa: E402
from ztyp_dump import archetypes  # noqa: E402

ARCH = 0x82D6FC83
import os
ZKEY = os.environ.get("ZKEY", "").split()  # tests: names that get the +0x10 key
FLAGS = {k: int(v, 0) for k, v in (x.split("=") for x in os.environ.get("ZFLAGS", "").split())}  # tests: "name=0x1000000 ..."


def drawable_bounds(path):
    b = Path(path).read_bytes()
    _, sf, _ = struct.unpack_from("<III", b, 4)
    raw = zlib.decompress(b[16:], -15)
    if str(path).endswith(".zft"):  # a fragment: its drawable hangs at +0x18
        raw = raw[struct.unpack_from("<Q", raw, 0x18)[0] & 0xFFFFFFF:]
    cx, cy, cz, r = struct.unpack_from("<4f", raw, 0x20)
    mn = struct.unpack_from("<3f", raw, 0x30)
    mx = struct.unpack_from("<3f", raw, 0x40)
    return (cx, cy, cz), r, mn, mx


def main():
    tpl = bytearray(Path(sys.argv[1]).read_bytes())
    out = Path(sys.argv[2])
    ours = [a.split(":", 1) for a in sys.argv[3:] if ":" in a]
    LOD = float(os.environ.get("ZLOD", 1500))
    m = Meta(bytes(tpl))
    stride = m.structs[ARCH]["size"]
    arch = list(archetypes(m))
    assert len(arch) >= len(ours)
    for i, a in enumerate(arch):
        o = (a["block_ptr"] & 0xFFFFFFF) + a["index"] * stride
        if i < len(ours):
            nm, zdr_path = ours[i][0].lower(), ours[i][1]
            c, r, mn, mx = drawable_bounds(zdr_path)
            tpl[o + 0x08:o + 0x30] = bytes(0x28)
            struct.pack_into("<Q", tpl, o + 0x08, mm3_64(nm))   # model key
            frag = zdr_path.endswith(".zft")
            struct.pack_into("<Q", tpl, o + (0x28 if frag else 0x20), mm3_64(nm))   # asset key: drawable +0x20, fragment +0x28
            lod = min(LOD, max(40.0, 60 * r)) if frag else LOD
            if nm in ZKEY: struct.pack_into("<Q", tpl, o + 0x10, mm3_64(nm))  # bounds key
            struct.pack_into("<f", tpl, o + 0x38, lod)
            struct.pack_into("<3f3f", tpl, o + 0x40, *mn, *mx)
            struct.pack_into("<3ff", tpl, o + 0x58, *c, r)
            struct.pack_into("<I", tpl, o + 0x68, FLAGS.get(nm, 0x1120000 if frag else 0))  # flags (stock solid props: 0x1000000 / 0x1120000)
            if frag: struct.pack_into("<I", tpl, o + 0x3C, FLAGS.get(nm, 0x1120000))  # stock fragments have their flags here as well
            if not frag:  # as on every static drawable type of GTA VI (13,842 of 13,842): without 0x80 the texture manager never looks at the model and it stays plain
                mark = FLAGS.get(nm, 0x20000080 if nm.endswith("_w") else 0x80)  # wires carry 0x20000000 as well
                for q in (0x30, 0x68): struct.pack_into("<I", tpl, o + q, mark)
                own = mm3_64(nm + "_type")  # +0xA0 and +0xA8: a number of its own; +0xB0: always 1
                struct.pack_into("<I", tpl, o + 0x6C, 0x10); struct.pack_into("<QQI", tpl, o + 0xA0, own, own, 1)
            struct.pack_into("<f", tpl, o + 0x70, lod)
            # +0x74 txd, +0x78 name, +0x7C clip dict, +0x80 physics, +0x84 asset type, +0x88 asset name, +0x8C extra
            solid = Path(os.environ.get("BOUNDS", "D:/GTAV/out/ny/bounds"), nm + ".zbn").exists()  # physics dict = own name, as on stock models
            own = 2 if frag else 3 if solid else 1  # 1: texture name (+0x74), 2: physics name (+0x80, only where there is such a file); stock drawables carry their own name in both
            if "ZSPLIT" in os.environ: own = joaat(nm) & 3  # test: four groups in one run
            struct.pack_into("<8I", tpl, o + 0x74, joaat(nm) if own & 1 else 0, joaat(nm), 0, joaat(nm) if own & 2 else 0, 1 if frag else 2, joaat(nm), 0, 0)
            tpl[o + 0x90:o + 0xA0] = bytes(16)                # no extensions
            print(f"{nm}: joaat {joaat(nm):08x} mm3 {mm3_64(nm):016x} bbox {[round(x, 1) for x in mn]} "
                  f"{[round(x, 1) for x in mx]} r {r:.1f}")
        else:
            nm = f"{out.stem}_t{i:03d}"
            struct.pack_into("<Q", tpl, o + 0x08, mm3_64(nm))
            struct.pack_into("<I", tpl, o + 0x78, joaat(nm))
    root = next(b for b in m.blocks if b["hash"] == 0xD98BB561)    # CMapTypes: +0x28 name
    struct.pack_into("<I", tpl, (root["ptr"] & 0xFFFFFFF) + 0x28, joaat(out.stem))
    version = int(sys.argv[sys.argv.index("--version") + 1], 0) if "--version" in sys.argv else 0x7A
    data = zdr.rsc8_loose(version, bytes(tpl), b"")  # raw deflate, version in the page-flag nibbles
    out.write_bytes(data)
    print(f"wrote {out} ({len(data)} bytes, {len(arch)} archetypes, version {version:#x})")


if __name__ == "__main__":
    main()
