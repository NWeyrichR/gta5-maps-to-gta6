# Wires between power poles (and every other cable)

**Status: working.** 121 tiles with wires, seen at 11 of 11 test places in and around Sandy Shores and at two in Paleto Bay, near and far, with no blinking in series of six pictures (65 to 98 FPS there).

![Wires by the lake](photos/wires-lake.jpg)
![Wires in Sandy Shores](photos/wires-town.jpg)

GTA V draws a wire as a flat ribbon with the shader `cable`: two points on each side of the line, and the shader turns the ribbon to the camera, keeps it from getting thinner than a pixel and swings it in the wind. GTA VI still has the same shader under the same name (joaat `0x01605013`), with the same settings and almost the same vertices. So the wires are neither tubes nor scripts: they are GTA VI's own wires with GTA V's points.

## Where the stock ones are

Drawables called `dn_cable_...`, `sn_cable_...`, `sn_cable2_...` in `levels.rpf`, about 8 KB each, one or a few wires per file. `tools/sample_shader.py` finds drawables by the name of a shader they use. 70 of the 417 hits were opened to compare their settings.

## Vertex

| Stream | Format | GTA VI | GTA V |
|---|---|---|---|
| position | `0x63` (3 floats) | place | position |
| normal | `0x63` (3 floats) | direction of the wire | normal |
| colour | `0x26` | r, g = phase of the wind (one value per wire), b = place along the wire 0..255, a = 255 | colour 0, same meaning |
| uv 0 | `0x42` (2 floats) | side: + or -1, second value | texcoord: + or - radius in metres, sag |
| uv 1 | `0x42` (2 floats) | side 0 / 1, second value | - |

GTA V keeps the radius in the vertex (0.01 to 0.03 m). The stock GTA VI files keep it in the material (`radiusScale`) and only the sign in the vertex. The converter sets `radiusScale` to 0.01 and writes `radius / 0.01`, so wires of several widths fit in one drawable.

## Material

| Offset in the constants | Name | Stock values |
|---|---|---|
| +0x00 | `radiusScale` | 0.003 to 0.008 |
| +0x04 | `fadeExponent` | 0.6 |
| +0x08 | `windAmount` | 0 or 1 |
| +0x10 | `cableDiffuse` | 0.1 to 1 |
| +0x20 | `cableDiffuse2` | same as `cableDiffuse` |
| +0x2C | `cableEmissive` | 0 |
| +0x30 | `cableUVScale` | 1 |

The names were found by hashing the setting names known from GTA V's shader and comparing them with the hashes in the file. The meaning of `fadeExponent` is taken from its name, not measured.

## Tool

`cables.py read` collects the geometries with the shader `cable` from the exported tiles. `cables.py build` writes one drawable per 200 m tile, `<tile>_w.zdr`, using a stock wire as the mould. It takes only the triangles whose middle lies in the tile, so a wire that crosses a border is shared by two files without a gap.

The points keep GTA V's order, so `along()` can count the metres along each wire for uv 1. Meshlets are closed at 9 m half size and carry their true bounds plus 0.5 m for the swing. (Stock wires have one meshlet each, all with the same constant bounds.) The three textures are single colours inside the file, with names of their own for every tile.

## The type and the placement

The drawable alone is not enough. These fields of the type (archetype `0x82D6FC83`) and the placement (`0xCE501483`) decide whether a wire is drawn. Values are those of 67 stock wire types and 277 stock wire placements:

| Record | Offset | Value | What happens otherwise |
|---|---|---|---|
| type | +0x30 and +0x68 | `0x20000080` | not drawn at all |
| type | **+0xB0** | **1** | see below |
| type | +0xA0 and +0xA8 | the same 64-bit number twice, its own for every wire | not tested alone |
| placement | +0x48 | `0x180014` | set together with the type flags |
| placement | +0x60 | 400 or 1200 m | we use 400 |

**+0xB0 is a set of bits.** Stock types with the flag `0x20000` have bit 2 set (value 3), wires never do. Our types were made from a template, and 105 of 121 wires had kept a 3 from it. With a 3 only one tile, sometimes none, was drawn at a time, and it changed while the camera stood still. The one tile that was always there was one of the 16 with a 1. +0xA0 and +0xB0 were corrected in the same step; the 16 tiles point to +0xB0. What bit 2 means is not known.

The swing in the wind is set (`windAmount` 1, phases from GTA V) but was not measured.

## What was ruled out on the way

Each of these was changed alone and made no difference: bounds of the meshlets (true, 100, 300 and 9000 m), size of the meshlets, the number of the geometry (+0x30 of the geometry, unique in every stock file, now unique in ours too), streaming (the models were loaded).

A crash while loading came from writing a texture key in the wrong place. The key of a texture reference is the u32 at `(pointer & ~3) + 4`; the record can lie before or after the reference.

## Finding such a fault

- `wire_overlay.py` and `wire_overlay.ps1` draw where every wire should be over a screenshot, one colour per tile. That showed that whole tiles were missing, not single wires.
- `wire_types.py` compares every field of the stock records with ours and prints only the differences.
- `burst.sh` takes six pictures of the same view, to see blinking.

## Wires that are only a picture (San Andreas)

GTA San Andreas has no wire geometry. It draws strips with a picture of three or four wires on them (`telewires_law`, `telewireslong`, `vgntelewires1`, ...; 301 models). `wires.py` turns them into real ones:

1. For each picture the places of its wires were read off once: straight ones as a constant `u`, hanging ones as a curve `v(u)`.
2. Each wire is laid through the strip's triangles: the part of the line inside a triangle, in picture coordinates, gives weights for its three corners, and those give a place in the world. The picture repeats, so every repeat gives a piece.
3. Pieces are joined end to end; a strip that is there twice (once for each side) counts once.
4. The line is cut at its poles (where it comes up and goes down again, or turns). Each span becomes a parabola as deep as the original's; a span that was dead straight gets 1.5 % of its length.
5. One drawable for each 256 m square, with this page's shader, type and placement values. glTF counts y upwards: with the axes left as they are in the game the converter lays every square on its side, and the result looks like loose zigzags in the sky. `wires.py` therefore compares the box in the written file with the wanted one. The strips are left out of the models they came from.

![Wires near Grove Street](photos/sa-wires.jpg)

Result: 11706 wires, about 350 km, in 224 drawables. Looked at in Los Santos, San Fierro, Las Venturas and the desert. Not touched: barbed wire, clothes lines, fences.
