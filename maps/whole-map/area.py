"""area.py: what every builder must know about the playable area. Coordinates of GTA VI unless said otherwise.
The whole map stands at GTA V's own heights: lakes and rivers are pieces of the game's water table, at any height, so nothing is lowered.
The exporter does the same: CWX_SHIFT=3200,-9200,28 and no CWX_RAMP (the tiles' files are 28 m above, as before)."""
R0, R1, DZ, DROP = 5300.0, 5950.0, 0.0, 0.0
def lift(y): return 0.0
def place(x, y, z): return x + 2400, y + 150, z   # GTA V -> GTA VI
def tiles(): return {tuple(map(int, l.split())) for l in open('D:/GTAV/out/ny/tiles_core.txt') if l.strip()}
def tile(x, y): return int((x + 800) // 200), int((y - 9350) // 200)    # playable tile of a point
# The game measures how far a piece is from its origin, height included. On the mountains the origins lie at the height of the land, not at 73 m,
# or the full version is never shown there. out/bases.txt: "x y metres above 73" of the tiles where that is not 0.
def bases():
    try: return {(int(a), int(b)): float(h) for a, b, h in (l.split() for l in open('D:/GTAV/out/bases.txt') if l.strip())}
    except FileNotFoundError: return {}
