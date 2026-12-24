"""not_drawn.py: models of GTA V that nobody sees directly, so they must not become part of a tile.
out/notdrawn.txt (cwx notdrawn): entities with the flags only-shadow, only-reflection, only-water-reflection or only-mirror and never placed without them.
Inside interiors the flags are not used: there the name tells. *_reflect, *intreflect, *reflect04: a room or tunnel once more for its wet floor. v_*_ext<n>: the city as seen out of a window, made of its far versions."""
import re,os
_F='D:/GTAV/out/notdrawn.txt';NAMES={l.strip() for l in open(_F)} if os.path.exists(_F) else set();RX=re.compile(r'reflect\d*$|^v_\w+_ext\d+(_build)?$')
def hidden(name): return name in NAMES or bool(RX.search(name))
