"""area_lists.py <area> <parts> <tiles x0,y0,x1,y1> <district>[,district ...]: spreads the districts' maps over <parts> lists of about the same number of entities. NORMAL: script maps that show the everyday state."""
import sys, re, os
NORMAL = set('vb_29_day vb_29_day_lod vb_30_day vb_33_dayprops vb_34_day vb_35_day vb_36_day hut05_open hut06_open '
    'dt1_03_gr_closed dt1_03_shutter atriumglstatic dt1_05_hc_remove dt1_05_hc_remove_lod dt1_05_fib2_normal dt1_17_oldbill dt1_17_oldbill_lod dt1_21_prop_lift_on fiblobbyfake fiblobbyfake_lod fakeint fakeint_lod rc12b_default bh1_08_carparkdoor bh1_16_doors_shut bh1_47_joshhse_unburnt bh1_47_joshhse_unburnt_lod facelobbyfake facelobbyfake_lod jewel2fake jewel2fake_lod golfflags sc1_01_oldbill sc1_01_oldbill_lod sc1_14_oldbill sc1_14_oldbill_lod sc1_21_stay_closed sc1_30_keep_closed carwash_with_spinners coroner_int_off kt_carwash ferris_finale_anim ferris_finale_anim_lod v_tunnel_hole v_tunnel_hole_lod'.split())   # Los Santos before any mission: banks, lobbies and the jewellery closed, old billboards, house not burnt
area, k, box, ds = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4].split(',')
N = {}
for l in open('D:/GTAV/out/region_all.txt', encoding='utf-8'):
    m = re.search(r'^(\S+) .* parent \S+ n (\d+)', l)
    if m: N.setdefault(m[1], int(m[2]))
M = [x for d in ds for x in open(f'D:/GTAV/extract/maps/{d}.txt').read().split()] + [n for d, n in map(str.split, open('D:/GTAV/out/maps_script.txt')) if d in ds and n[:-5] in NORMAL]
P = [[] for _ in range(k)]; S = [0] * k
for n in sorted(set(M), key=lambda n: (-N[n], n)): i = S.index(min(S)); P[i].append(n); S[i] += N[n]
os.makedirs('D:/GTAV/extract/lists', exist_ok=True); open(f'D:/GTAV/extract/lists/{area}.box', 'w', newline='\n').write(box + '\n')
for i, p in enumerate(P): open(f'D:/GTAV/extract/lists/{area}{i}.txt', 'w', newline='\n').write('\n'.join(sorted(p)) + '\n')
print(area, len(set(M)), 'maps, entities per part', S)
