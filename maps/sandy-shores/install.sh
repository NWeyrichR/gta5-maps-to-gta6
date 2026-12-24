#!/bin/bash
# install.sh: everything that is built -> D:/SANDY/stream (hard links, nothing is copied: same disk), then use_map.ps1 sandy; game closed
cd /d/SANDY || exit 1; S=stream/vc2vi_ss; mkdir -p $S
python - <<'P'
import os, glob
S = 'D:/SANDY/stream/vc2vi_ss/'; want = {}
for g in ('out/ny/tiles/*.zdr', 'out/ny/detail/*.zdr', 'out/far/zdr/*.zdr', 'out/ny/vc2vi_ss_all*.ztyp', 'out/ny/vc2vi_sd_all*.ztyp', 'out/far/vc2vi_sar_all*.ztyp', 'out/ny/vc2vi_sp_all*.ztyp', 'out/ny/vc2vi_sl_all*.ztyp', 'out/ny/vc2vi_sv_all*.ztyp', 'out/zft/*.zft', 'out/vb/on/*.zbn', 'out/maptile/minimap_*.zdd', 'out/lights/*.zmap', 'out/maps/*.zmap'):
    for f in glob.glob('D:/SANDY/' + g): want[os.path.basename(f)] = f
for n in os.listdir(S):
    if n not in want: os.remove(S + n)
for n, f in want.items():
    if os.path.exists(S + n):
        if os.path.samefile(S + n, f): continue
        os.remove(S + n)
    os.link(f, S + n)
print('installed:', len(want), 'files', sum(os.path.getsize(f) for f in want.values()) // 1000000, 'MB')
P
pwsh -NoProfile -File tools/use_map.ps1 sandy
cp out/waterquads.txt "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_waterquads.txt"
cp out/areas.txt "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_areas.txt"
cp out/roads.bin "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_roads.bin"
cp out/law.txt "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_law.txt"
cp out/level.txt "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_level.txt"
cp out/vb/static.txt "/c/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_static.txt"
