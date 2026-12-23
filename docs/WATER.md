# Water: lakes and rivers without the sea

Found on 23 December 2026 (build 1.0.2.1). Lakes and rivers at any height, as GTA VI's own water: people swim and dive in it, fish live in it, it has waves and reflections. No object, no script and no trick with the ocean is involved.

## GTA VI still uses GTA V's water quads

All water of the world, the sea included, is one table in memory. A piece is GTA V's `CWaterQuad`: a rectangle or a right triangle of one height. The numbers of GTA V's `water.xml` fit without change, opacities included.

Pointer at `image + 0x92DB3B0`, to a structure `m`:

- `[m]`: the list of pieces, 0x2C bytes each. Stock has 7216, and room for about 16 more.
- `m + 0x140`: the grid. 60 columns (x) by 68 rows (y) of 512 m cells, 12 bytes each: `i16 count, i16 first`, then four more i16 (probably waves and calm areas; not studied).
- `column = (x + 19456) // 512`, `row = (y + 17408) // 512`, `cell = column * 68 + row`.

| Offset | Type | Meaning |
|---|---|---|
| +0x00 | 4 x i16 | min x, min y, max x, max y, whole metres |
| +0x08 | 4 x u8 | opacity at the corners (`a1` to `a4` of `water.xml`; 26 nearly everywhere) |
| +0x10 | f32, f32 | triangle: slope and offset of the line `y = slope * x + offset`; 0, 0 for a rectangle |
| +0x18 | f32 | height |
| +0x1C | u8 | type |
| +0x20 | 4 x u8 | `02 02 02 02` |
| +0x28 | 2 x u8 | `01 45` for the sea, `01 41` for most inland lakes |

| Type | Slope | Water lies | Right angle at |
|---|---|---|---|
| 0 | - | whole rectangle | - |
| 1 | negative | below the line | min x, min y |
| 2 | positive | above | min x, max y |
| 3 | negative | above | max x, max y |
| 4 | positive | below | max x, min y |

The stock sea lies at 0.3; stock lakes from 2.1 to 40.

**A piece must lie inside one cell.** The game only looks at the pieces of the cell a point is in. Our first test piece crossed a border, and the player fell through the half without an entry.

## How a map gets its water

1. `make_water.py` reads GTA V's `water.xml`, moves the quads to their place in GTA VI and cuts them at the cell borders. A triangle becomes a smaller triangle on each side and a rectangle. It checks itself: 77 quads became 135 pieces, 1850920 m2 before and 1850883 after (rounding to metres).
2. The result is `plugins/vc2vi_waterquads.txt`: `hole x0 y0 x1 y1` takes the stock sea away there, `quad ...` adds a piece.
3. The plugin (`apply_water` in `lib.rs`) copies the stock list into a longer one of its own, adds our pieces, swaps the pointer, and only then changes the cells: the old cells are right for both lists, so there is no moment with a wrong table. 40 cells changed. It is done again if the game makes a new table.

There is now no sea under the Alamo Sea or under the land round it. Rivers are the same thing: rows of small pieces.

![The Alamo Sea](photos/water-lake.jpg)
![Swimming in it](photos/water-swim.jpg)

## Tests

| Test | Result |
|---|---|
| One piece at height 12, in the running game | swimming and in water, stable at 11.54, surface, diving, fish |
| Alamo Sea with our table | surface to the shore, reflections, the player swims, 80 to 126 FPS |
| River at 2080, 4540 | water between the banks |
| Boats, and a river that changes height | not tested yet with the table |

## Tried before

- **Moving the map down** so that the ocean filled the lake. It worked, but the whole map had to sit 30 m lower. It is no longer needed.
- `WATER::_SET_GLOBAL_WATER_HEIGHT_OFFSET "f32->"` moves the whole ocean.
- **Water objects in the map file.** Stock lakes also have surface pieces (`cd4709973b506cd2`, 64 x 64 m) and volumes (`3379f05dca9a6e90`). They show waves, but nobody swims in them.
- **A collision sheet** with the filter of stock water (`0x8000000, 0, 0x3e00000, 0`, material `0x84004d9c`), as an object and as fixed collision of the map: the player falls through. Swimming asks the table, not the collision.
