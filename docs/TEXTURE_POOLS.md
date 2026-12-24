# Textures from the game's own pools

Instead of carrying its textures, a model can only name them; the game then streams them, level by level, from its texture pools (`data\ttdb\...\*.ttpf`).
The plugin adds the port's textures to four of those pools (`ttdb_props_0_3` .. `_3_3`) without changing any file of the game.

## 1. Index of a pool

| Part | Size | Content |
|---|---|---|
| header `ETPF` | 16 | +4 number of textures |
| records | 16 each | see below |
| keys | 8 each | mm3_64 of the name, ascending; `key & 3` is the number of the pool |
| table of data steps | | one entry per 64 KB step |

Record (four u32):

| Word | Bits |
|---|---|
| a | `(w-1) \| (h-1) << 14 \| (mips - near) << 28` |
| b | `near \| format << 3 \| 1 << 21 \| mode << 23` |
| c | low 21 bits: place of the data, in 4 KB pages; the bits above depend on the size |
| d | depends on the size |

Mode 0 has tiles of 64 KB, modes 2, 4 and 6 tiles of 4 KB. `near` = the largest levels, loaded only close by (mode 2: 0, everything at once).

**Copy the combination the game uses for the size.** In the four pools every kind (mode, format, width, height, levels, near) has exactly one value for the
upper bits of c and for d (311 kinds). Examples for 8-byte blocks: 512x512 = mode 6, near 3, 8 levels; 1024x1024 = mode 4, near 3; 256x256 = mode 4, near 1; 64x64 = mode 2.
A combination of our own (mode 0, near 1 for a 512x512 BC1) loads, looks right close by, and has scrambled far levels: smeared graffiti, blank signs, checkered curtains.
`make_pool.py` (`kinds`) reads the table from the installed game. Seen in the game on 24 December: the graffiti behind the flowers is readable from afar. All 8,754 textures now use a combination the game itself has.

## 2. How the game looks a texture up

One hash over all pools: bucket = `key & 0xFFF`; an entry holds `key >> 23` (41 bits), the pool (8 bits) and the index (15 bits, so 32,768 textures per pool).
New keys must sort behind the last stock key. All 8,754 added keys were found in the running game this way.

## 3. The reference in the model

A texture parameter holds {pointer to a record `{6, 0, joaat}`, mm3_64 of the name}.
**Bit 0 of that pointer must be set.** All 164,539 references looked at in stock models have it. The dictionary of the model may be empty.

## 4. Order of the blocks inside a 64 KB tile

Use the table in VISE's `ttpf.py` (`PATTERNS_64K`). It is **not** the standard swizzle: for 8-byte blocks (BC1, BC4) it differs from VODKA's `vtile` mode 9,
and data tiled that way shows as a fine checker pattern in the game. 4 KB tiles are the standard swizzle (`vtile` mode 5) for every block size.

A mistake worth remembering: large rectangles on every surface were not a tiling error. They were the soda machine's own textures: our models are made from
that prop, and setting bit 0 on the names left over from it made the game load them. Set the bit only on the names we wrote.

## 5. Tools

`make_pool.py` builds the added index and data, `pool_bit.py` corrects tiles built without bit 0, `plugin/vc2vi_map/src/pool.rs` serves them.
With `plugins/vc2vi_debug.txt` present, the plugin logs how many of the added textures are in use.
