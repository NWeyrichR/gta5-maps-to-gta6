# GTA VI file formats

Everything here is for build **1.0.2.1** (`game_scarlett_master.exe`, the Xbox version running through VODKA). Hexadecimal numbers are byte offsets; `RVA` is an address inside the executable.

**How to read it:** no mark = seen working in the game with our own files. **(read)** = taken from code or stock files, without a test of its own.

## 1. Identifiers

| Kind | How it is computed |
|---|---|
| 32-bit name | `joaat` of the lower-case name, as in GTA V |
| 64-bit name (models, files, textures) | low 64 bits of MurmurHash3 x64 128, seed 0, lower-case name (`tools/mm3.py`, `vise.mm3_64`) |

`tools/hashname` finds a typeable name for any 64-bit value.

## 2. Loose RSC8 file

This is the format VISE takes in `mods/stream`.

```
+0   "RSC8"
+4   u32  version
+8   u32  system page size   | version >> 4
+12  u32  graphics page size | version & 0xF
+16  ONE raw deflate stream (windowBits -15): system + graphics
```

- The size is rounded up to 16 and stored as `(n & 0x7FFF0000) | (n & 0xFFF0)`.
- **Pages above 64 KiB:** pad to a multiple of 64 KiB. The game allocates the big part and the small part separately; data that straddles them crashes the game.
- The game checks the version through the low 4 bits of both sizes (RVA `0x258E292`). If it does not match, the model becomes invalid.
- **These do not work:** zlib with its header, no compression, one stream per block as in the RPF, and the `0x1F00 | version` header the game builds for its own files.
- Pointers: `0x5xxxxxxx` = system page, `0x6xxxxxxx` = graphics page.

| Extension | Content | Version |
|---|---|---|
| `.zdr` | drawable (model) | 0xB1 |
| `.zdd` | drawable dictionary (pause map) | 0xB1 |
| `.ztyp`, `.zmap` | types and placements | 0x7A |
| `.zbn` | collision | 47 |
| `.ztd` | texture dictionary | 3 (read) |
| `.zft` | fragment | 98 (read) |

A `.zbn` must be written with deflate level 0: VISE wants the file to be at least as long as its pages (`store_bounds.py`).

## 3. RPF9 (the game's archives)

- The table of contents is encrypted. The tools here do not open it: they scan the archive for resources.
- A resource starts at a multiple of 4 KiB with 16 zero bytes, followed by zlib streams (`78 DA`) aligned to 16 bytes, one per block of up to 64 KiB.
- The system page ends at the first stream that passes the value at +8. Using that value directly as the size is wrong.

## 4. Metadata (`.ztyp`, `.zmap`)

Mark `0DRP` + `0x7A` at +0x10. Structure table at +0x28 (32 B each), enums at +0x30, blocks at +0x38 (16 B: hash, size, pointer), u16 counts at +0x48. Reader: `tools/meta7a.py`.

| Structure | Hash | Size |
|---|---|---|
| CMapData | `D3593FA6` | 0x460 |
| CEntityDef | `CE501483` | 0x90 |
| CMapTypes | `D98BB561` (name at +0x28) | |
| CBaseArchetypeDef | `82D6FC83` | 0xB8 |

### Archetype (CBaseArchetypeDef)

| Field | Content |
|---|---|
| +0x08 | 64-bit key of the model |
| +0x10 | 64-bit key of collision or textures (we leave it 0) |
| +0x20 | 64-bit key of the drawable file |
| +0x38 | view distance |
| +0x40, +0x4C | box: minimum and maximum |
| +0x58, +0x64 | sphere: centre and radius |
| +0x68 | flags |
| +0x70 | HD texture distance |
| +0x74 | texture dictionary (joaat) |
| **+0x78** | **name (joaat)** |
| +0x80 | physics dictionary: its own name when there is collision |
| +0x84 | type: 2 = drawable |
| +0x88 | file name (joaat) |
| +0x90 | extensions, 16 bytes |

Fill in +0x80 only if the collision exists, or the game waits for it forever (read in AmericasM).

### Placement (CEntityDef, read)

| Offset | Field |
|---|---|
| +0x08 | GUID (u64) |
| +0x10 | inverse rotation |
| +0x20 | **64-bit name of the model** (mm3_64). An earlier version of this page called it the GUID: that mistake is why our first map files showed nothing |
| +0x38 | position |
| +0x44 | joaat of the model |
| +0x48 | flags |
| +0x54 / +0x58 | scale |
| +0x5C | i16: place of the parent in the **parent map** (-1 = none) |
| +0x60 | view distance (-1 = the archetype's) |
| +0x64 | distance at which the children take over |
| +0x68 | number of children |
| +0x7E | level: 0 full, 1 and 2 simpler, 5 stands alone |
| +0x7F | 0 with a parent, 255 without (255 on a child crashes the game) |

Map file (CMapData): +0x08 joaat of the name, +0x10 64-bit name, +0x28 64-bit name of the parent map, +0x68 joaat of the parent map, +0x80 flags (1 = only loads on request), +0x84 content, +0x90/+0xA0 streaming box, +0xB0/+0xC0 box of the entities, +0xD0 entity list.

**A new `.zmap` never shows up.** VISE 0.9.5 skips new map files. A stock map can be replaced, though: the light files are done that way, and since Paleto Bay the whole map is. See [The map as GTA VI's own map files](NATIVE-MAP.md).

### Page header (read in stock maps)

| Field | Content |
|---|---|
| +0x08 | start of the type tables; the data lies before them |
| +0x20 | number of the root block, counted from 1 |
| +0x38 | block list: {type, size, pointer} |
| +0x4C | number of blocks, one per type |
| **+0x4E** | **4 KB pages kept in memory after loading; 0 keeps all** |

A reference is `offset << 20 | block number`. Resource version of stock maps: 3. Order in the file: header, data, block list, type tables. Above 64 KB the size must be a multiple of 64 KB.

### Distant lights (`CMapData`)

Each field is an array: {reference, u16 count, u16 capacity}. The parent file has the first table at +656, the child has the second at +496.

| DIST | Content |
|---|---|
| +0 | position, 3 floats |
| +16 | colour, u32: red is the low byte |
| +32 | intensity (street lamps about 1,300) |
| +48, +64 | hash of the set, unique number |
| +80, +96, +112 | blink times and phase, half floats (1.0 when it does not blink) |
| +128 | blink pattern |
| +144 | type: 1 point, 2 spot, 4 capsule |
| +160 | flag |
| +192 | box of each group |
| +208 | lamps of each group: array of u16 arrays |
| +304 | category, u16 |

| LOD | Content |
|---|---|
| +0 | direction, 3 floats |
| +16, +32 | range, falloff exponent |
| +48 | state, u8 (96 for ours) |
| +64, +80 | inner and outer cone, degrees x 1.4117647 |
| +96 | tangent, 2 half floats |
| +112 | box of each group, range included |
| +128 | first and last clip plane |
| +144 | u8, 255 in most lamps |

The meaning of the state, the flag and the last byte is not known; ours copy common stock values.

## 5. Drawable (`.zdr`)

### Root

| Field | Content |
|---|---|
| +0x10 | shader group |
| +0x20 | sphere |
| +0x30, +0x40 | box |
| +0x50 to +0x68 | levels of detail: {pointer to the model list, u16 count} |
| +0x70 | 4 switch distances |
| +0x80 to +0x8F | draw masks |
| +0xB0 | streaming record |
| +0xC8 | **embedded collision** |

### Model

- +0x08 geometry list, +0x10 u16 count, +0x20 u16 shader of each geometry.
- **+0x18 boxes:** with more than one geometry, the **overall box comes first**. In the wrong order each part is culled by its neighbour's box and the ground vanishes up close.
- **+0x35 = n << 1 and +0x36 = n:** a second count. If the template's value stays, only that many are drawn. Limit: 127 geometries.

### Streaming record (+0xB0)

Five lists {pointer, u16, u16}: texture density (4 floats per geometry), LOD ranges, model ranges, geometry ranges, 80-byte boxes. It must list **every geometry of every level**. The game sizes a stack array from this count: a smaller value crashes it at `0x528A1F7`.

### Geometry (0xA0 bytes)

- +0x08 vertex descriptor (sits at +0x50); +0x40 "view" {index descriptor, u16 meshlets, u16 triangles, u32 remap << 8}; +0x90 table of 80 u32 with the offset of each stream.
- Descriptor: +0x08 size in u32, +0x10 kind (`0x1601` vertices, `0x1380` indices), +0x18 graphics pointer.
- Path to the indices: geometry+0x40 → view → descriptor+0x18. Skipping one step wiped 141 KB of our own mesh.
- Table: [4] normal, [16] stream 6, [20] stream 8, [24] colour, [28] UV, [78] = `(vertices * 4) << 8 | 0x71`.

### Vertices (block `0x4042`)

Stream `k` at +4k: `(offset / 2) << 8 | format`. Same order as stock: position, normal, 6, 8, colour, UV.

| Stream | Format | Content |
|---|---|---|
| 0 | 0x42 | position, u64 |
| 1 | 0x26 | colour; **byte 2 is a layer index**: if it is wrong the mesh is invisible |
| 2 | 0x21 | octahedral normal: x bits 0-9, y 10-19, bit 31 set |
| 3 | 0x28 | UV, s16 / 8192: only reaches from -4 to 4 |
| 6 | 0x26 | `FF000000` |
| 8 | 0x25 | 2 |

Position: value 0 = bits 8-31; value 1 = bits 32-47 (high) + 0-7 (low); value 2 = bits 48-63, only 16 bits. Base at +0x60, the 16-bit axis at +0x6C, step at +0x70. Axis order: (a+1, a+2, a).

- **Always use a = 2.** With another axis, parts appeared lying down or up in the sky, although stock files do use others.
- **One ruler for all parts:** power-of-two steps and whole-metre origins. With one ruler per part, borders do not meet and dark lines appear.
- **UV:** GTA V's ground reaches 88. It has to be cut or shifted, or it turns into stripes.

### Meshlets

12-byte header: u16 n, `0x8000`, u16 triangles, 0, u16 remap, 0. Then n 16-byte descriptors, one u32 per triangle (3 indices of 7 bits + meshlet in bits 21-31) and the u16 remap.

| Descriptor | Content |
|---|---|
| +0 u16 | **`(triangles - 1) << 7 \| (vertices - 1)`** |
| +2 f16 | radius |
| +4, +6 u16 | start of remap and of triangles |
| +8 u32 | centre x (bits 0-11), y (12-23), scale (28-31) |
| +12 u32 | centre z (bits 0-11) |

- The first field was checked on 222 of 222 stock meshlets. We took it for a view cone, and that caused cracks and loose polygons.
- Centre in metres: `(q - 0x7FF) / 16`, so ±128 m from the origin. Bigger pieces use a huge radius (`RAD_ADD=9000`) so they are never culled. On the pause map the scale is `2^(code - 4)` m.
- Limits: 128 vertices and 128 triangles per meshlet, 2048 meshlets per geometry (64 on the pause map). Keep the radius under 9 m, or they vanish up close.

### Shader

- 0x40-byte record: +0 hash, +4 mark `meta` (`0x6D657461`), +0x08 constants, +0x10 textures, +0x20 parameters, **+0x39 draw bucket**, +0x3C mask `0xFF00 | 1 << bucket`, +0x3A size of the constants.
- **Bucket 0** = opaque. **Bucket 3** = alpha test at 0.5 (trees, fences, decals). We found no gradual transparency: it is imitated with dithering.
- A texture dictionary **without entries** needs 0 in both list pointers (`+0x20`, `+0x30` of the dictionary), as in the game's own files. Ours held the address where the lists would have started. In a file whose system page is not padded, that is exactly the end of the page, and the game stops at `0x4DA6315` when such a tile streams in, some seconds after the map appears. This only came up when all textures of a tile moved to the game's pools: 40 of 1204 files. With them repaired the whole map ran for over 20 minutes and through eight places. `check_end.py` looks for it and runs before every installation.
- Every shader needs its **own copy** of the texture list. If shared, the game fixes the pointers twice and closes at `0x4DA6315`.
- The other levels of detail must not point to a shader that does not exist: crash at `0x4FF082F`.
- **Colour:** the common prop shader only uses the brightness of the texture and tints it with a palette, so everything turns grey. The soda machine's shader (`0x512937B5`) has a second layer in full colour, and that is the one we use.

| Parameter | Hash |
|---|---|
| `diffusetex` | `C8E8C282` |
| `diffusetex2` (colour) | `0DF47048` |
| normal | `1E77BF4C` |
| `speculartex` | `C6F46E79` |
| `tintpalettetex` | `2C8D7182` |

## 6. Textures

- They are embedded in the drawable: dictionary at shader group +0x08, joaat keys in order.
- 0x70-byte structure: +0x08 and +0x0C size, +0x18 data, +0x38 width and height, +0x3F DXGI format (71 BC1, 77 BC3, 98 BC7), +0x42 levels. The size is `(u16 +0x0C & 0xFFF) * u32 +0x08`; VODKA refuses zero.
- The data is swizzled in console mode `SW_4KB_S` (5). `tools/vtile` does it with VODKA's own code. Levels smaller than 16 blocks a side are left out.
- **Unique name per file.** Two textures with the same name loaded together crash the game.

## 7. Collision (`.zbn`)

- The game uses the collision **embedded in the drawable** (+0xC8), with the archetype's physics dictionary equal to its name. A loose `.zbn` is accepted but not used for objects.
- The template brings its own box (37 cm): it has to be replaced.
- 176-byte root, kind 6: +112 children, +120/+128 matrices, +136 filters, +152 count, +160 tree (only above 5 children). 1 to 16 children.
- 336-byte child, kind 5: +17 = `0x41`, +136 faces (16 B: 3 indices and 3 neighbours), +144 step, +160 centre, +176 s16 vertices, +208/+212 counts, +240 material, +304 tree (up to 4 triangles per leaf).
- Filter for walking: `3E 0 7F33E40 20`. Most common material: `0x74CE`. Last value of the matrix = 0.
- Limit of 65535 triangles per child. Only one side is solid: counter-clockwise seen from above.

The general layout came from AmericasM's code; the embedding, the filter, the `0x41` and the matrix came from comparing with stock files.

## 8. Pause map

See [PAUSE-MAP.md](PAUSE-MAP.md).

## Fields of a type (archetype `0x82D6FC83`) that a template leaves behind

+0xA0 = +0xA8: a 64-bit number, never zero in the stock files read. +0xB0: bits; 1, 3, 6 and 7 occur. Types made from a stock template keep the template's values. For wires that made most of them invisible ([WIRES.md](WIRES.md#the-type-and-the-placement)). Every geometry of a drawable also has a number of its own at +0x30, lowest byte 0.

## Parts of a breakable GTA V object hang on bones

Lamp posts and signals are fragments (`.yft`). Their stiff parts are stored around their own bone, not around the foot of the object. Without the bone the arm of a lamp post lies on the road and the lights of a signal are in the ground: in our export the arm of `prop_streetlight_03` was at the foot of an 8.3 m pole.

For a model with `HasSkin == 0`, move every vertex and normal by `Skeleton.Bones[BoneIndex].AbsTransform` before the place of the object. After that the arm is at 7.8 to 8.8 m. `cwx world2` does it and lists the models concerned in `boned.txt`; in two map files of Paleto Bay there were 19, among them signals, hydrants, bins, post boxes, a barrier and a gate.

The map has to be exported and built again for this; that has not been done yet.

### What GTA VI's own static models have

Read from 270,963 types and their placements (`stock_types.py`, `stock_fields.py`):

| Field of the type | Buildings | Far versions |
|---|---|---|
| +0x30 and +0x68 flags | `0x80` | `0x20000080` or `0x20000001` |
| +0x6C | `0x10` | |
| +0x74 texture name, +0x80 physics name | the model's own name | |
| +0xA0 and +0xA8 | the same number, its own | |
| +0xB0 | 1 | |
| Placement +0x48 | `0x180094`, distance -1 | `0x180014`, distance as in the type |

Flag `0x20000` makes a model an object (kind 4) and is not used for buildings. In memory: +0x84 `0x20` = has a physics name, +0x98 `0x10` = has streamed textures (from the index of the package, see [WHOLE-MAP.md](WHOLE-MAP.md)).
