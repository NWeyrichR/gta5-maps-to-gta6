"""Phase 0: build loose RSC8 .zmap test files from a carved stock map-data system page.

Each variant is a copy of the template's entities, lifted by dz metres, with a fresh map name
hash and GUIDs, written with a different header version byte so one in-game test tells which
version the RawStreamer accepts.

Usage: make_test_zmap.py template.sys outdir
"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from meta7a import Meta  # noqa: E402

CMAPDATA, CENTITYDEF = 0xD3593FA6, 0xCE501483
VARIANTS = [(0x01, 40.0), (0x02, 80.0), (0x7A, 120.0), (0x41, 160.0)]


def joaat(text):
    h = 0
    for c in text.lower().encode():
        h = (h + c) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= h >> 11
    return (h + (h << 15)) & 0xFFFFFFFF


def page_flags(size):
    size = (size + 15) // 16 * 16
    big, small = size & 0x7FFF0000, size & 0xFFF0
    assert big + small == size and size < 0x80000000
    return big | small


def rsc8(version, sysb, gfx=b""):
    head = b"RSC8" + bytes([version, 0, 0, 0]) + struct.pack("<II", page_flags(len(sysb)), page_flags(len(gfx)) if gfx else 0)
    sys_padded = sysb + bytes((-len(sysb)) % 16)
    body = zlib.compress(sys_padded + gfx, 9)
    return head + body + bytes((-len(body)) % 16)


def build(template, stem, dz, salt):
    b = bytearray(template)
    m = Meta(bytes(b))
    md = next(x for x in m.blocks if x["hash"] == CMAPDATA)
    mo = md["ptr"] & 0xFFFFFFF
    struct.pack_into("<I", b, mo + 0x08, joaat(stem))       # name
    struct.pack_into("<Q", b, mo + 0x10, 0)                  # 64-bit name (unknown hash): cleared
    for ext in (0x90, 0xA0, 0xB0, 0xC0):                     # streaming / entities extents min, max
        z = struct.unpack_from("<f", b, mo + ext + 8)[0]
        struct.pack_into("<f", b, mo + ext + 8, z + dz)
    eb = next(x for x in m.blocks if x["hash"] == CENTITYDEF)
    eo = eb["ptr"] & 0xFFFFFFF
    for i in range(eb["size"] // 0x90):
        o = eo + i * 0x90
        z = struct.unpack_from("<f", b, o + 0x40)[0]
        struct.pack_into("<f", b, o + 0x40, z + dz)
        guid = struct.unpack_from("<Q", b, o + 0x20)[0]
        struct.pack_into("<Q", b, o + 0x20, guid ^ salt)
    return bytes(b)


def main():
    template = Path(sys.argv[1]).read_bytes()
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for version, dz in VARIANTS:
        stem = f"vc2vi_test_v{version:02x}"
        sysb = build(template, stem, dz, salt=0x5643325649000000 | version)
        data = rsc8(version, sysb)
        (out / f"{stem}.zmap").write_bytes(data)
        # round-trip check
        back = zlib.decompress(data[16:])[:len(sysb)]
        assert back == sysb
        ents = Meta(back).entities()
        print(f"{stem}.zmap {len(data)} bytes, version 0x{version:02x}, name {joaat(stem):08x}, "
              f"first entity at {[round(v, 1) for v in ents[0]['pos']]}")


if __name__ == "__main__":
    main()
