"""Phase 0b: build an add-on .ztyp whose archetypes have new names but reuse stock drawables/textures.

Every archetype of the template is renamed (name32 at +0x74, name64 at +0x08) so no stock archetype
is registered twice. Asset, texture and physics references stay, so the game draws stock models.

Usage: make_test_ztyp.py template.sys names.txt out.ztyp target_stock_name new_name [version]
"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from meta7a import Meta  # noqa: E402
from make_test_zmap import joaat, rsc8  # noqa: E402
from mm3 import mm3_64  # noqa: E402
from ztyp_dump import load_names, archetypes  # noqa: E402

ARCH = 0x82D6FC83


def main():
    tpl = bytearray(Path(sys.argv[1]).read_bytes())
    names = load_names(sys.argv[2])
    out = Path(sys.argv[3])
    target, new_name = sys.argv[4].lower(), sys.argv[5].lower()
    version = int(sys.argv[6], 0) if len(sys.argv) > 6 else 2
    m = Meta(bytes(tpl))
    stride = m.structs[ARCH]["size"]
    renamed = []
    hit = False
    for a in archetypes(m):
        o = (a["block_ptr"] & 0xFFFFFFF) + a["index"] * stride
        old64 = struct.unpack_from("<Q", tpl, o + 0x08)[0]
        stock = names.get(a["name"])
        nm = new_name if stock == target else f"vc2vi_t{a['index']:03d}"
        hit |= stock == target
        struct.pack_into("<Q", tpl, o + 0x08, mm3_64(nm))
        struct.pack_into("<I", tpl, o + 0x74, joaat(nm))
        renamed.append((nm, stock, old64))
    if not hit:
        raise SystemExit(f"{target} not in template")
    data = rsc8(version, bytes(tpl))
    out.write_bytes(data)
    back = zlib.decompress(data[16:])[:len(tpl)]
    assert back == bytes(tpl)
    for nm, stock, old64 in renamed:
        if nm == new_name:
            print(f"{nm}: mm3 {mm3_64(nm):016x} joaat {joaat(nm):08x} (was {stock}, {old64:016x})")
    print(f"wrote {out} ({len(data)} bytes, {len(renamed)} archetypes, version 0x{version:02x})")


if __name__ == "__main__":
    main()
