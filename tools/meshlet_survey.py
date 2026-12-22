"""Collect every stock meshlet (descriptor + its triangles) from extracted VI drawables."""
import glob, math, struct, sys, json
sys.path.insert(0, 'D:/VC2VI/tools')
import zdr

def f16(h): return struct.unpack('<e', struct.pack('<H', h))[0]

def survey(path):
    z = zdr.load(path); s = bytes(z.sys); G = bytes(z.gfx)
    d = zdr.Drawable(s + G, len(s))
    Q = lambda o: struct.unpack_from('<Q', s, o)[0]
    P = lambda o: Q(o) & 0xfffffff
    out = []
    seen = set()
    for o in range(0, len(s) - 0xA0, 16):
        try:
            if Q(o + 8) >> 28 != 5 or Q(o + 0x40) >> 28 != 5 or Q(o + 0x90) >> 28 != 5: continue
            vbd = P(o + 8); view = P(o + 0x40); ibd = P(view)
            vg = Q(vbd + 0x18); ig = Q(ibd + 0x18)
            if vg >> 28 != 6 or ig >> 28 != 6: continue
            vg &= 0xfffffff; ig &= 0xfffffff
            if (vg, ig) in seen: continue
            n, f, t, z0, r, z1 = struct.unpack_from('<HHHHHH', G, ig)
            if f != 0x8000: continue
            me = d.mesh(vg); pts = me['points']
            seen.add((vg, ig))
            ds = [struct.unpack_from('<HHHHII', G, ig + 12 + 16 * k) for k in range(n)]
            rem = struct.unpack_from(f'<{r}H', G, ig + 12 + 16 * n + 4 * t)
            tw = struct.unpack_from(f'<{t}I', G, ig + 12 + 16 * n)
            for k, dd in enumerate(ds):
                a0 = dd[2]; b0 = ds[k + 1][2] if k + 1 < n else r
                tris = [[rem[a0 + ((w >> (7 * j)) & 127)] for j in range(3)] for w in tw if (w >> 21) == k]
                vidx = list(rem[a0:b0])
                out.append(dict(file=path.split('\\')[-1][:30], a=dd[0], r=f16(dd[1]),
                                c=[(dd[4] & 0xfff), (dd[4] >> 12) & 0xfff, dd[5] & 0xfff], ehi=dd[5] >> 12, chi=dd[4] >> 24,
                                pts=[pts[i] for i in vidx], tris=[[vidx.index(i) for i in t3] for t3 in tris]))
        except Exception:
            continue
    return out

if __name__ == '__main__':
    allm = []
    for p in glob.glob('D:/VC2VI/extract/zdr/*.res') + glob.glob('D:/VC2VI/extract/zvend/*.res'):
        m = survey(p); allm += m
        print(p.split('\\')[-1][:40], len(m))
    json.dump(allm, open('D:/VC2VI/extract/meshlets.json', 'w'))
    print('total', len(allm))
