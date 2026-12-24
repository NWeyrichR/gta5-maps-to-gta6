# Starting GTA VI without its own map

In GTA V a total conversion replaces the *level*: the list of files the game loads as its world. GTA VI still works this way. This page says how the level is put together and how the plugin takes Leonida out of it. Addresses are for game version 1.0.2.1, relative to the start of the image.

## 1. What a level is

| What | Where |
|---|---|
| Table of levels | pointer `0x9EDDC88`, u16 count `0x9EDDC90`, 0xC0 bytes each |
| Current level (counted from 1) | `0x694A02C`, set by `0x5EBED40` |
| Level to start with | `0x6842894` |
| Load level N | `0x5A889F0`, then `0x1D0CA90` with the path of its file |

The table has **one** entry in the retail game:

| Field | Value |
|---|---|
| +0x10 | `commoncrc:\data\levels\americas\americas`, the file with the list |
| +0x30 | `common_non_final:\levels\americas\americas.meta` |
| +0x40 | `Americas World`, the name to show |
| +0x50 | `americas`, the short name |
| +0x74 | box of the world: -13312, -9728, -302 to 5120, 11264, 404 |

We found no command or native that picks another level. A second entry would need every file a level has, so we did not write one: we change what the only level loads.

## 2. The list

The loader (`0x2746960`, `0x27439E0`) reads `.zmt`, `.meta` and also plain `.xml`. It registers the files in the data file manager: pointer at `0xABCD238`, count at +0, array at +8, 0xC0 bytes each, path at +0, type at +0x90 (0 = package).

World and game are in separate packages:

| Packages | Content |
|---|---|
| `levels/americas/map/terrain/` | ground and buildings by square of the grid |
| `levels/americas/map/environment/island_01/` | the towns |
| `levels/americas/map/environment/sea_01/`, `water/` | the sea and its floor, rivers |
| `levels/americas/interiors/` | interiors |
| `levels/americas/vehicles/`, `packs/`, `data/` | vehicles, people, weapons, scripts |

## 3. Leaving packages out

For every file of a list the loader calls `0x53525C0(path)` and drops the file if the answer is 0. The plugin puts itself in front of that function. `plugins/vc2vi_level.txt` holds the pieces of a path to refuse, one per line; `!` in front keeps a file all the same:

```
levels/americas/map/terrain/
levels/americas/map/environment/island_01/
!fh_shl_metadata.rpf
```

The exception is needed because VISE takes a `.zmap` only in place of a stock one, and three of the files we replace are in that package. With it missing the game starts, the ground carries, and only the sea is drawn.

With `vc2vi_debug.txt` in the same folder the plugin also writes `vc2vi_packages.txt`: every file asked for, `+` kept and `-` left out. To find the package of a stock map, compare the archive number in the `rpfHandle` lines of `vise.log` (upper 16 bits) with the order of that list. The two differ by a fixed number (82 for us).

The hook has to be in before the list is read, so the plugin looks for the game every 5 ms when the file is there.

## 4. Result

- 2,271 of 9,962 files are left out. The game passes the loading screen and our map comes up as usual.
- Video memory by the trailer: 5.8 GB. The runs with Leonida's packages gave 6.0 to 6.1 GB there.
- To go back, delete `vc2vi_level.txt`.

**Not checked:** story missions, which expect Leonida; the pause map; long sessions. The player is still created at the place in the save game before our script moves them.

## Without Leonida's people and traffic

These packages can be left out as well; the game loads and runs without them:

| Package | What goes away |
|---|---|
| `scenario/scenarioregions.rpf`, `scenarios/regions/` | places where people sit, work and stand, and the respawn points |
| `ai/popzonespawnerinfo`, `ai/shapespawnerinfo` | spawners of people and parked cars |

`road_nodes.rpf` stays: the plugin takes the numbers it needs off its list ([ROADS.md](ROADS.md)).

Side effect: the game's normal respawn hangs on a black screen, see [DEATH-AND-CAMERAS.md](DEATH-AND-CAMERAS.md).

Still left of Leonida: its inland rivers and lakes, and part of its lights.

## The border also breaks vehicles

Found and stopped on 24 December 2026. Outside GTA VI's own playable area the game wears a vehicle down until it stops. Test: `car_border.luau`, a parked car, health values from 0 to 1.

| Place | Engine | Body | Player |
|---|---|---|---|
| 4900 6600 60, beyond the border | 0.026 after 5 s, 0 after 25 s; will not drive | 0.82 after 25 s | unhurt |
| 4300 3950 60, control | 1 for 40 s | 1 | unhurt |

How it was found, with `who_calls.py` (hardware breakpoints on up to four functions of the running game, call stacks printed, nothing written to the code):

1. The engine's health is worked out from a record per part; the damage is a number at `+0x10` of the record. `FOLLOW=` takes that address from the moment our test reads the health, and from then on watches who writes it.
2. The writer is the ordinary damage routine: `0x2529B0` (amount times scale) and `0x2532C0`. It runs through a job, `0x5104AA0`, for all parts of a vehicle.
3. `DUMP=` prints the event it works on. Two captures beyond the border agree in: source `0x402A95E0` at `+0x1328`, amount 200 at `+0x1800`, -1 at `+0x1804`, kind 8 at `+0x180C`.

**False trails.** `0x479A670` was called 48 times in one run and never in the control, and looked like the cause; in the next run the car broke without a single call. One run and one control are not enough. And the first dump showed the event of another object, because the breakpoint was not tied to our car.

Who makes the event is still unknown. The plugin therefore stops it at the place where it becomes damage (`wear` in `lib.rs`): an event with exactly these four values gets scale 0, and the game's own routine goes its way for "no damage". 

| Test with the plugin | Engine | Tank | Body |
|---|---|---|---|
| 45 s at 4900 6600 60 | 1 | 1 | 1 |
| dropped from about 40 m in the town | 1 | 1 | 0.993 |

So damage from a fall still arrives at the body. Ordinary damage to the engine (bullets, hard crashes) has not been tested with it.

A plugin build that also logged effect kinds met two crashes while loading, both at `0x968724` (a table of 400 entries full). The logger is gone from the source.
