"""Bisect why re-written meshes are invisible. Only LOD0 geometry 0 of the template changes.
   python -I v2vi_bisect.py <template.res> <out.zdr> <mode>
   mode: reloc  = original vertex + meshlet buffers copied to the end of the gfx page
         myvb   = our vertex buffer (from the decoded mesh) + original meshlet buffer (copied)
         myib   = original vertex buffer (copied) + our meshlet buffer
"""
import struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import zdr, v2vi

def decode(d, vg, ig):
    g = d.gfx
    m = d.mesh(vg); n = m["verts"]
    offs = {k: (v >> 8) * 2 for k, v in enumerate(m["slots"]) if v}
    def octd(w):
        x = (w & 1023) / 1023 * 2 - 1; y = ((w >> 10) & 1023) / 1023 * 2 - 1; z = 1 - abs(x) - abs(y); t = max(-z, 0)
        x += -t if x >= 0 else t; y += -t if y >= 0 else t; l = (x*x + y*y + z*z) ** .5 or 1
        return x / l, y / l, z / l
    vs = []
    for i in range(n):
        u, v = struct.unpack_from("<hh", g, vg + offs[3] + 4 * i)
        vs.append(list(m["points"][i]) + list(octd(struct.unpack_from("<I", g, vg + offs[2] + 4 * i)[0])) + [u / 8192, v / 8192])
    return vs, d.indices(ig)["tris"]

tpl, out, mode = sys.argv[1:4]
d = zdr.load(tpl)
s, g = bytearray(d.sys), bytearray(d.gfx)
Q = lambda o: struct.unpack_from("<Q", s, o)[0]
P = lambda o: Q(o) & 0xFFFFFFF
model = P(P(P(0x50)))
geo = P(P(model + 8))
vbd, view = P(geo + 8), P(geo + 0x40)
ibd = P(view)
vg, ig = Q(vbd + 0x18) & 0xFFFFFFF, Q(ibd + 0x18) & 0xFFFFFFF
vsz, isz = struct.unpack_from("<I", s, vbd + 8)[0] * 4, struct.unpack_from("<I", s, ibd + 8)[0] * 4
vb, ib = bytes(g[vg:vg + vsz]), bytes(g[ig:ig + isz])
vs, fs = decode(d, vg, ig)
if mode.startswith("myvb"):
    orig = vb
    vb, offsets, mn, mx = v2vi.vertex_blob(vb[:0x80], vs)
    assert len(vb) == vsz, (len(vb), vsz)
    vb = bytearray(vb)
    n = len(vs)
    keep = {"myvb_orignrm": 2, "myvb_origcol": 1}.get(mode)
    if keep is not None:
        o = offsets[keep]
        vb[o:o + 4 * n] = orig[o:o + 4 * n]
    vb = bytes(vb)
if mode in ("origib_realdesc", "origib_lo2"):
    ib = bytearray(ib)
    n_, _, t_, _, r_, _ = struct.unpack_from("<6H", ib, 0)
    rem = struct.unpack_from(f"<{r_}H", ib, 0x0C + 16 * n_ + 4 * t_)
    for k in range(n_):
        o = 0x0C + 16 * k
        rs = struct.unpack_from("<H", ib, o + 4)[0]
        re = struct.unpack_from("<H", ib, o + 16 + 4)[0] if k + 1 < n_ else r_
        if mode == "origib_lo2":
            struct.pack_into("<H", ib, o, v2vi.f16(2.0))
        else:
            a, rr, c, e = v2vi.cull_desc([vs[i][:3] for i in rem[rs:re]])
            struct.pack_into("<HH", ib, o, a, rr)
            struct.pack_into("<II", ib, o + 8, c, e)
    ib = bytes(ib)
if mode == "origib_mydesc":
    import math
    mn = [min(v[k] for v in vs) for k in range(3)]; mx = [max(v[k] for v in vs) for k in range(3)]
    r = math.sqrt(sum(((mx[k] - mn[k]) / 2) ** 2 for k in range(3)))
    ib = bytearray(ib)
    for k in range(struct.unpack_from("<H", ib, 0)[0]):
        o = 0x0C + 16 * k
        struct.pack_into("<HH", ib, o, v2vi.f16(2.0), v2vi.f16(r))
        struct.pack_into("<II", ib, o + 8, 0x7FF7FF, 0x7FF)
    ib = bytes(ib)
if mode == "myib":
    import math
    mn = [min(v[k] for v in vs) for k in range(3)]; mx = [max(v[k] for v in vs) for k in range(3)]
    r = math.sqrt(sum(((mx[k] - mn[k]) / 2) ** 2 for k in range(3)))
    ib, nml, ntri, nrem = v2vi.meshlet_buffer(fs, [v[:3] for v in vs])
    struct.pack_into("<HHI", s, view + 8, nml, ntri, nrem << 8)
def append(data):
    g.extend(bytes((-len(g)) % 256)); off = len(g); g.extend(data); return off
vo, io = append(vb), append(ib)
g.extend(bytes((-len(g)) % 16))
struct.pack_into("<I", s, vbd + 8, len(vb) // 4); struct.pack_into("<Q", s, vbd + 0x18, 0x60000000 | vo)
struct.pack_into("<I", s, ibd + 8, len(ib) // 4); struct.pack_into("<Q", s, ibd + 0x18, 0x60000000 | io)
Path(out).write_bytes(zdr.rsc8_loose(0xB1, bytes(s), bytes(g)))
print(out, mode, len(vs), "verts", len(fs), "tris")
