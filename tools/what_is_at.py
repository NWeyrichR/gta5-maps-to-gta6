"""what_is_at.py x y [radius] file...: which GTA V materials lie at a place (GTA V coordinates): shader, textures, layers, height, vertex colours"""
import sys, collections
x, y, r = map(float, sys.argv[1:4]); C = collections.OrderedDict()
for f in sys.argv[4:]:
    e = g = l = ''; vs = []; fresh = True
    for line in open(f, buffering=1 << 22):
        k = line[0]
        if k == 'v':
            if not fresh: vs = []; fresh = True
            vs.append(line)
        elif k == 'f':
            fresh = False; p = [vs[int(i)].split() for i in line.split()[1:4]]; X = [float(q[1]) for q in p]; Y = [float(q[2]) for q in p]
            if min(X) > x + r or max(X) < x - r or min(Y) > y + r or max(Y) < y - r: continue
            d = (X[1]-X[0])*(Y[2]-Y[0]) - (X[2]-X[0])*(Y[1]-Y[0])
            if abs(d) < 1e-6: continue
            b = ((x-X[0])*(Y[2]-Y[0]) - (X[2]-X[0])*(y-Y[0]))/d; c = ((X[1]-X[0])*(y-Y[0]) - (x-X[0])*(Y[1]-Y[0]))/d
            a = C.setdefault((e, g, l), [0, False, [], set()]); a[0] += 1; a[1] |= min(b, c, 1-b-c) >= 0; a[2] += [float(q[3]) for q in p]; a[3].update(tuple(q[9:11]) for q in p)
        elif k == 'g': g = line.strip(); l = ''
        elif k == 'l': l = line.strip()
        elif k == 'e': e = line.strip()
for (e, g, l), (n, on, z, col) in C.items(): print('UNDER' if on else '     ', n, 'z %.2f..%.2f' % (min(z), max(z)), e, '|', g, '|', l[:330], '|', list(col)[:3])
