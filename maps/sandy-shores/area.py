"""area.py: what every builder must know about the playable area. Coordinates of GTA VI unless said otherwise.
The Alamo Sea is at 30 m and the ocean at 0 in GTA V, while GTA VI has one sea level: the land rises 30 m between the two, in the mountains.
The exporter does the same to all models (CWX_RAMP=5300,5950,30, GTA V coordinates)."""
R0, R1, DZ = 5300.0, 5950.0, 30.0
def lift(y):  # y in GTA VI -> metres added to GTA V's height - 30
    t = max(0.0, min(1.0, (y - 150 - R0) / (R1 - R0))); return DZ * t * t * (3 - 2 * t)
def place(x, y, z): return x + 2400, y + 150, z - 30 + lift(y + 150)   # GTA V -> GTA VI
def tiles(): return {tuple(map(int, l.split())) for l in open('D:/SANDY/out/ny/tiles_core.txt') if l.strip()}
def tile(x, y): return int((x + 800) // 200), int((y - 9350) // 200)    # playable tile of a point
# The game measures how far a piece is from its origin, height included. On the mountains the origins lie at the height of the land, not at 73 m,
# or the full version is never shown there. out/bases.txt: "x y metres above 73" of the tiles where that is not 0.
def bases():
    try: return {(int(a), int(b)): float(h) for a, b, h in (l.split() for l in open('D:/SANDY/out/bases.txt') if l.strip())}
    except FileNotFoundError: return {}
