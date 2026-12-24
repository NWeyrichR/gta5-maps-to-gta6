# Plants: GTA VI's own trees, bushes and grass

GTA VI never places a tree as an ordinary object. All plants stand in **prop instance lists** inside the map files. This page says how they are stored and how `make_veg.py` puts them where GTA V has its own.

## 1. What the game has

`list_names.py` finds about 2,200 resources that start with `veg_` (bushes, trees, grass, weeds, hedges, corals). Most bushes and trees come as three files: the 3D plant (`.zft`, a fragment), `<name>_imposter` (its picture from afar) and `<name>_batchlod`.

`vi_catalog.py` reads all metadata of `levels.rpf` once and writes every type (size, distance, flags) and how often each model is placed. `veg_catalog.py` joins it with the names.

## 2. Where the lists are

In CMapData at **+0x148** (`rage__fwPropInstanceListDef`, `BA049770`, 0x170 bytes each) and +0x158 (grass, `7C475B5D`). The content flags at +0x84 have `0x400` set. A stock pair of files:

- near file (`0x401`): the 3D plants; its parent is
- far file (`0x402`): the same lists in the same order, with the imposters.

## 3. A list (0x170 bytes)

Checked on 127 stock lists.

| Offset | Content |
|---|---|
| +0x08 | own number |
| +0x20, +0x44 | model: 64-bit key and joaat |
| +0x38 | middle of the positions |
| +0x48 | 0; 0x4000 for an imposter list |
| **+0x5C** | i16: the parent, **counted after the entities of the parent file** (-1 = none) |
| +0x60 | distance of the list = +0x168 + half the diagonal of the box |
| +0x68 | number of children: 1 for an imposter list |
| +0x7C | 0,0,0,0 with a parent; 0,0,1,255 imposter; 0,0,5,255 alone |
| +0x90 | the instances |
| +0xA0 | box of the plants; the two w values are the smallest and largest x of a position |
| +0xC0 | 1024 bits: which cells of the box hold a plant |
| +0x140 | size of a cell; +0x144: columns, rows, bits per row |
| +0x148 | one bit per plant, all set |
| +0x160, +0x164 | smallest and largest scale |
| +0x168 | distance of one plant |
| +0x16C | 1 for the 3D plant |

An instance has 64 bytes and lies in the graphics page: a 3 x 4 matrix with the scale in it, 1 / scale, ground colour, 1 / scale, two shade bytes.

**The mistake that crashed the game:** +0x5C was set to the number of the list. The loader (`23d0c70`) walks entities and lists as one row: numbers below the entity count are entities. Our plants became children of ground tiles, and the game later read a tile as if it were a list (`14a7251`). Stock far files hold no entities, so the samples did not show it.

Pointers inside a map: the low 20 bits are the block, the rest the byte offset.

**The second mistake: the mark in the map store.** The game keeps a record of every map (`image + 0xA024230`, entries of 0x30 bytes at +0x38). Its u16 at **+0x28 is a copy of the content flags** of the *stock* file. Our maps stand in the slots of stock maps without lists, so the store said "no lists" and the game freed the file once its objects were made. Ordinary objects are copied out of the file, but a list object points straight into it (+0x110), so the next look at a plant read foreign memory (crash at `526cf02`). `store_flags.py` compares the marks of stock maps: every one with lists has `0x400`. The plugin (`vc2vi_map`) now sets that bit for our slots, next to the box and the distance it already corrects there. Since then the plants stay.

## 4. From GTA V to GTA VI

1. `export_plants.sh` writes where each of GTA V's 131,000 plants stands: position, turn, scale. The turn in that file is the true one (`rot_check.py`).
2. `make_veg.py` holds the table "GTA V plant -> GTA VI plants". The size follows the height of a tree or the width of a bush. Long weeds become several plants. Trees stand upright, bushes follow the slope.
3. `make_map_veg.py` writes objects and lists into one map file. Its pattern is a stock map with both (`23d884000`).

## 5. Plants that were walls

GTA V gives grass, agaves and weeds a collision with **no kind at all**; there the type of the object decides. `v_bound.py` took "no kind" for solid. Leaf surfaces without a kind now count as plants. No piece of the ground has such a surface, so nothing else changes.

## 6. Rocks

The same system carries GTA V's 2,628 loose rocks (`export_rocks.sh`, kind `rock` in `make_veg.py`). For each model the three GTA VI rocks (`rock_granite_*`, `rock_field_stone_*`) closest in proportions are used, also turned by 90 degrees, middle on middle and with one scale in all directions. Rocks have no far picture; their distance grows with their width.

## 7. The beach sand

GTA VI's dunes (`nb_nrb_02_dune_01_d_*`) use three textures: colour `681ffe9f59446ca6`, relief `7043d8d8773ad3e5`, shine `3d8c0ad1258a2829`, 1024 x 1024. Their material has the same parameters as the one of our tiles (`C8E8C282`, `1E77BF4C`, `C6F46E79`). So a tile does not carry a copy: it names the texture (64-bit key and joaat) and the game takes it out of its own pools. `ny_build.py` does this for the 35 sand textures of GTA V (`SAND`, `VI_SAND`). All of them repeat every 6 m (`sand_scale.py`), so the size on the ground stays the same. See-through sand decals keep GTA V's texture, because GTA VI's has no alpha. `vi_tex.py` reads a texture out of the pools, to look at it and for the mixed pictures of far tiles.
