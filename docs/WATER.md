# Water above the sea

Found on 23 December 2026 (build 1.0.2.1). Goal: lakes and rivers at their own height, without moving GTA VI's ocean.

## What works, seen in the game

- GTA VI has inland water at any height. A stock lake at -2893, 6694 lies at 112 m; the player swims and dives there.
- Its surface is made of pieces placed in map files like any object (`levels/americas/map/environment/water/`). Put into our own map file, the same pieces show waves and reflections 40 m above the Alamo Sea.
- `WATER::_SET_GLOBAL_WATER_HEIGHT_OFFSET "f32->"` moves the whole ocean: at 50 the player swam at 36 m, 0 puts it back.

## The pieces

Named by 64-bit key only. Flags of the entity: `0x180014`.

| Piece | Key | joaat | Size | Distance |
|---|---|---|---|---|
| surface | `cd4709973b506cd2` | `db05214e` | 64 x 64 m, flat | 289 m |
| volume | `3379f05dca9a6e90` | `5068318c` | 64 x 64 m, 60 m deep | 121 m |

A stock lake also has surfaces of 128 m (seen up to about 900 m) and one of the whole lake (6 and 20 km). `gen_map.py` reads `out/water.txt`: `surface|volume x y z`.

## What does not work yet

- **Nobody swims in it.** The player falls through surface and volume. The stock collision is a thin sheet exactly at the height of the water, filter `0x8000000, 0, 0x3e00000, 0`, material `0x84004d9c`, in separate `*_water_bvh` packages. The same sheet on an object made by script (`make_water_sheet.py`) did not carry the player either. We think the game only looks for water in the fixed collision of the map; not proven.
- **The pieces are missing at the first load.** Our map is read before the river models are known, and those entities stay empty. After going far away and coming back they are there.
- Made by script (`_CREATE_OBJECT`), the pieces exist but show nothing.

## Lamps and the level

The plugin knew the two lamp files by their slot. Leaving out packages moves the slots (53228 became 3314), so all lamps were gone. They are now found by name.
