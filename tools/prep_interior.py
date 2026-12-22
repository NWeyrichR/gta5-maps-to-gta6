"""prep_interior.py: extract/ny2/int/mesh.txt (cwx world2, prologue06_int = v_cashdepot) -> extract/ny2/intp: state of the prologue after the
robbery. Vault and loading gate open, swing doors opened on their hinge, script-only and reflection-only pieces left out."""
import os, shutil
R = 'D:/VC2VI/extract/ny2/'; SRC = R + 'int/'; OUT = ('_refem', '_refonly', 'vfx_root', 'prop_gar_door_a_01', 'plg_', 'prop_dest_cctv', 'prop_cs_police_torch_02', 'rec_mirror')
os.makedirs(R + 'intp', exist_ok=True); shutil.copytree(SRC + 'tex', R + 'intp/tex', dirs_exist_ok=True)
WALLS = ('plogint_vau_refem', 'plogint_vaultdoo_refonly', 'plogint_co1_refem')
def walls(e):
    """Only the wall materials of a reflection piece (no steel door: the vault stays open). The storage side of the vault has no wall in
    any file, so it is the corridor wall (y 4155.1, facing south) mirrored to y 4167.4, plus the 0.4 m step to the next wall."""
    out, mir, blk = [e[0]], [], []
    def flush():
        if not blk or 'cashdepot_wall' not in blk[0]: return
        out.extend(blk)
        if 'co1_refem' not in e[0]: return
        V = [l.split() for l in blk if l[0] == 'v']; Y = 4155.1 - 9350; keep = [abs(float(v[2]) - Y) < .15 for v in V]
        F = [l.split() for l in blk if l[0] == 'f']; F = [f for f in F if all(keep[int(i)] for i in f[1:4])]
        if not F: return
        mir.append(blk[0])
        for v in V:
            v = v[:]; v[2] = f'{4167.4 + 4155.1 - 2 * 9350 - float(v[2]):.4f}'; v[5] = f'{-float(v[5]):.3f}'; mir.append(' '.join(v) + '\n')
        mir.extend(f'f {f[1]} {f[3]} {f[2]}\n' for f in F)
        x, zs = 4503.3 + 800, [float(V[int(i)][3]) for f in F for i in f[1:4]]; q = V[int(F[0][1])]; mir.append(blk[0])  # step
        for y, z in ((4167.0, min(zs)), (4167.4, min(zs)), (4167.4, max(zs)), (4167.0, max(zs))):
            mir.append(f'v {x:.4f} {y - 9350:.4f} {z:.4f} 1.000 0.000 0.000 {(y - 4167) / 2:.5f} {(max(zs) - z) / 2:.5f} {q[9]} {q[10]}\n')
        mir.extend(['f 0 1 2\n', 'f 0 2 3\n'])
    for l in e[1:]:
        if l[0] == 'g': flush(); blk = [l]
        else: blk.append(l)
    flush(); return out + mir
ents = []
for l in open(SRC + 'mesh.txt'):
    if l[0] == 'e': ents.append([l])
    else: ents[-1].append(l)
n = 0
with open(R + 'intp/mesh.txt', 'w') as f:
    for e in ents:
        name = e[0].split()[1]
        if name in WALLS: e = walls(e)  # the vault's outer walls exist only in GTA V's reflection pieces
        elif any(name.startswith(k) if k == 'plg_' else k in name for k in OUT): n += 1; continue
        if name.startswith('v_ilev_cd_door'):  # hinge: the end of the leaf away from its twin (double door), else the low end
            P = [(float(q[1]), float(q[2])) for q in (l.split() for l in e if l[0] == 'v')]
            x0, x1, y0, y1 = min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P)
            hx, hy = (x0 + x1) / 2 if x1 - x0 < .5 else (x1 if 5308.6 < x0 < 5309.2 else x0), (y0 + y1) / 2 if y1 - y0 < .5 else y0
            s = -1 if hx == x1 else 1
            for i, l in enumerate(e):
                if l[0] == 'v':
                    q = l.split(); x, y, a, b = float(q[1]) - hx, float(q[2]) - hy, float(q[4]), float(q[5])
                    q[1:3] = [f'{hx - s * y:.4f}', f'{hy + s * x:.4f}']; q[4:6] = [f'{-s * b:.3f}', f'{s * a:.3f}']; e[i] = ' '.join(q) + '\n'
            print('open', name, round(hx - 800, 1), round(hy + 9350, 1))
        f.writelines(e)
print(len(ents) - n, 'pieces,', n, 'left out')
