# San Andreas' people on the streets

The models come from `ped.py`, `skel.py`, `pedbody.py`, `heads.py` (San Andreas' body on VI's skeleton); who stands where comes from `walk.py`, `pop.py`, `scenery.py`, `scenes.py` and `life.py`.

## What it takes until somebody spawns

If one of these is missing nobody comes, and the game says nothing.

1. **Walkable ground.** No part of a navmesh body may cross a 64 KB end.
2. **Spawner areas in a layer of their own**, manifest row kind `0x2E7B396A`, not in the layer of the scenes (`0x6F13E211`).
3. **A chain of names:** area -> list -> sets of models -> profiles -> 64-bit key of the model.
4. **The right moment.** The lists are put together before the DLC packs are opened, and a list with no known model is barred for good (`+0x68` = 1). Our people's metadata has to be read right after the game's own.
5. **The check word** at the end of a PSO file changed by hand. With a wrong one the whole file is refused.

Population type 4 means "spawned by an area". Do not count heads to see whether it works: fish and other animals count too. `who.py`-like tools have to look at the names.

## Roads and parking

`roadnet.py` builds the road regions with spawn links, crossings and the rails; `cars.py` chooses VI's vehicles from up to 1995; `bays.py` finds painted bays in the ground's pictures and sets parked cars straight into them.
