"""Phase 1 packing test: write one stock prop drawable per packing variant, unchanged (round trip).
The game marks a model invalid when it refuses its file, so STREAMING::IS_MODEL_VALID tells which packing works.
Usage: zdr_variants.py archive carved_dir out_dir"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import read_resource  # noqa: E402
from make_test_zmap import page_flags  # noqa: E402
import zdr  # noqa: E402

VARIANTS = {
    # name: (packing, version). Round 6: the loose-file codec is inflate with windowBits -15
    # (RVA 0x1331660 -> 0x1331190): ONE raw deflate stream over sys + gfx, like V's RSC7.
    # Header: "RSC8", version byte, 0, 0, 0, sys flags | version >> 4, gfx flags | version & 0xf
    # (the 0x1f00 form, RVA 0x28ced60, takes another path that crashed in pointer fix-up).
    "prop_am_tablet_01a": ("raw1", 0xB1),
}


def header(version, sys_len, gfx_len):
    sf = page_flags(sys_len) | (version >> 4) & 0xF
    gf = (page_flags(gfx_len) if gfx_len else 0) | version & 0xF
    return b"RSC8" + struct.pack("<III", version, sf, gf)


def pad16(b):
    return b + bytes((-len(b)) % 16)


def main():
    arc, carved, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    size = Path(arc).stat().st_size
    with open(arc, "rb") as f:
        for name, (packing, version) in VARIANTS.items():
            res_path = next(carved.glob(f"{name}@*.res"))
            off = int(res_path.stem.split("@")[1], 16)
            data, streams = read_resource(f, off, size)
            if not res_path.with_suffix(".res.streams").exists():
                Path(str(res_path) + ".streams").write_text(" ".join(str(s[2]) for s in streams))
            d = zdr.load(res_path)
            sysb, gfx = bytes(d.sys), bytes(d.gfx)
            assert sysb + gfx == data
            if packing == "archive":
                f.seek(streams[0][0])
                body = f.read(streams[-1][1] - streams[0][0])
            elif packing == "zlib1":
                body = zlib.compress(pad16(sysb) + gfx, 9)
            elif packing == "raw1":
                c = zlib.compressobj(9, zlib.DEFLATED, -15)
                body = c.compress(pad16(sysb) + gfx) + c.flush()
            elif packing == "plain":
                body = pad16(sysb) + gfx
            elif packing == "zlib_pages":
                body = pad16(zlib.compress(sysb, 9)) + zlib.compress(gfx, 9)
            blob = header(version, len(sysb), len(gfx)) + pad16(body)
            (out / f"{name}.zdr").write_bytes(blob)
            print(f"{name}.zdr {packing:10} v{version:#04x} sys {len(sysb)} gfx {len(gfx)} streams {[s[2] for s in streams]} -> {len(blob)} bytes")


if __name__ == "__main__":
    main()
