# Static collision: GTA V's own ground in GTA VI's own list

Found and tested on 23 December 2026 (game build 1.0.2.1). This replaced every earlier trick for solid ground: hidden copies of the scenery that followed the player, height corrections for people, and cars pushed along by a script.

## What was wrong before

The collision was packed into the visible scenery. It was only solid close to the player, made from the *visible* mesh, and had one single surface. Consequences: people half in the ground, cars that did not reach the player, no stairs, sand that sounded like rock, and once a hidden copy that tumbled around in the sky.

## How GTA VI does it

The store **"Static Bounds"** (image+`0xAAD3DA0`) lists every collision file (`.zbn`, RSC8 version 47 = `0x2F`, in world coordinates) with a box. The game loads what is near and drops it again, for the player, people and cars alike.

| Offset | Content |
|---|---|
| +0x08 | first streaming index of the store |
| +0x38 | pointers to what is loaded, 8 bytes per slot |
| +0x80, +0x88 | map of names (u64 key, u32 slot, u32 next) and its size |
| +0x9C | slots in use (3,593 in the stock game, room for 100,000) |
| +0xB0 | the part that decides what is loaded |
| +0xC8 | kind, u16 per slot. **0x80 = switched off**; from bit 9 on the sort |
| +0xE0 | half size, packed 11, 11 and 10 bits, in metres |
| +0x100, +0x110, +0x120 | centre x, y, z, one array of f32 each |
| +0x130 | squared reach; -1 = unused |
| +0x1CC | **metres around the box, per sort: 150, 80, 2000** |
| +0x1E8 | factors for these; the game writes them anew all the time |

## Getting our files in

VISE opens loose `.zbn` files but leaves type 6 (collision) out when it enters new names, so nothing happens with them. The plugin `vc2vi_map` does the rest (`put_ground`):

1. The table of loose files: `[image+0x98D4B30]`, +0x10, first entry, +8 = device; blocks of 1,024 entries of 0x30 bytes from +0x25A8. An entry has the RSC8 header (version at +4) and the path at +0x20.
2. `RegisterStreamingFile (u32 *index, u32 number)` at image+`0x258E220` enters a file. VISE has replaced its first instructions, so check the bytes behind them.
3. Slot = index - first index. Write kind 0, half size, centre, and last the squared reach.
4. 24 files at a time, so no frame gets long.

`vc2vi_static.txt` holds name and box of each file.

**Kind 0 and not 0x280.** 0x280 is what most of the stock slots show on the ported map, but those are the ones that had been switched off with Leonida.

**450 m and not 150.** A car without ground is frozen by the game. Leonida's files are small; ours are 200 m tiles, and patrol cars start some 400 m away. With 150 m they stood frozen on the road for ever. 450 m loads 31 tiles instead of 6 and costs about 50 MB and no measurable frame time.

## Making the files

- `cwx bounds` writes all of GTA V's own collision in a box as triangles, with surface and marks; `cwx propbounds` does the same for props that stand in the map.
- `surfaces.py` turns GTA V's surfaces into GTA VI's. A surface's number is 18 + (ELF hash of its name) % 32749; 403 names are known.
- `v_bound.py split`, then `v_bound.py build` make one file for each 200 m tile: 472 files, 780 MB.
- The filters of the children use **the same numbers as GTA V**: 0x3C bodies and wheels, 0x3E both kinds, 0x02 bullets, camera and feet.
- A material is a u64: surface 16 bits, procedural 8, room 5, density 3, marks 16 from bit 32 (stairs, not climbable, see through ...), colour 8.

## Results

- 472 of 472 files in the list, 0 failed. 11 points all over the map tested: the player stands 1.03 m above the ground, as in Leonida.
- People stand and walk at the right height without any help.
- The game drives cars by itself (see [Traffic by the game itself](ROADS.md#traffic-by-the-game-itself)).

Tools: `put_bounds.py` (our slots and whether they are loaded), `bounds_reach.py` (the metres).

## Collision from another game (San Andreas, 2026-12-28)

Three faults made the ported collision look broken:

1. **A solid box as large as the model.** The converter gives every drawable a simple bound of its own at +0xC8, a box around the whole model. Beside our real collision it made invisible walls and ceilings. Changing the box's type words does not help. Setting the pointer at **+0xC8 to 0** does (`maps/san-andreas/hollow.py`; `whole.py` does it for new builds).
2. **Faces the wrong way round.** San Andreas' faces run clockwise. The collision of GTA VI is solid from one side only, so they must be turned.
3. **Buildings that exist only as far models** had no collision.

Measured, not judged by eye: `t_ray.py` sends rays down and level through the running game (`START_EXPENSIVE_SYNCHRONOUS_SHAPE_TEST_LOS_PROBE` 0x4462E00, `GET_SHAPE_TEST_RESULT` 0x445F390) and compares each hit with San Andreas' own collision.

| Place | Rays down that agree, before | after |
|---|---|---|
| Grove Street | 9 of 100 | 100 |
| San Fierro | | 98 |
| Las Venturas | | 99 |
| Mount Chiliad | | 97 |
| Desert | | 100 |

A few open meshes can still be walked through from behind, as they have one side in the original too.
