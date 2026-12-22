"""prep_interior.py: extract/ny2/int/mesh.txt (cwx world2, prologue06_int = v_cashdepot) -> extract/ny2/intp: state of the prologue after the
robbery. Vault and loading gate open, swing doors opened on their hinge, script-only and reflection-only pieces left out."""
import os, shutil
R = 'D:/VC2VI/extract/ny2/'; OUT = ('_refem', '_refonly', 'vfx_root', 'prop_gar_door_a_01', 'plg_', 'prop_dest_cctv', 'prop_cs_police_torch_02', 'rec_mirror')
os.makedirs(R + 'intp', exist_ok=True); shutil.copytree(R + 'int/tex', R + 'intp/tex', dirs_exist_ok=True)
ents = []
for l in open(R + 'int/mesh.txt'):
    if l[0] == 'e': ents.append([l])
    else: ents[-1].append(l)
n = 0
with open(R + 'intp/mesh.txt', 'w') as f:
    for e in ents:
        name = e[0].split()[1]
        if any(name.startswith(k) if k == 'plg_' else k in name for k in OUT): n += 1; continue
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
