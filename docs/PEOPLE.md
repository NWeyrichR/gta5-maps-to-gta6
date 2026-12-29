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

## Nobody of VI's own left

VI has 5392 sets of people. Drivers of a kind of car, police crews and scenes name them directly, so replacing the known police sets left original people in cars and patrol cars now and then. All sets lead to a profile (`poppedprofiles`), so `pop.py` (`everybody`) changes the body there: 3262 human profiles get a San Andreas model of the same sex and trade. Weapons, faction and role stay. A profile is human if it is tagged male (`Male`) or female (`6D155A1B`); animals and Jason are left alone.

Checked with three stars in Los Santos: before, five policemen with VI's model 905a787467808668; after, San Andreas' officers only.

Trap when testing: raise the stars once in a fresh game. After many changes of level in one session the police stopped coming for a while.
