# Props that move, bend and break (fragments)

Status: the format below is read and a converter (`frag.py`) writes files in it. GTA VI's own props work in the map (last section); of GTA V's converted ones a few stand in the game and still have to be tested for bending and breaking.

GTA VI keeps every prop that can be pushed, bent or broken in a *fragment*: file type `.zft`, resource version `0x62`, name ending in `.#ft` inside the archives. `find_frags.py` lists them (10,496 in the game's archive); `frag_show.py` prints what one is made of.

## The page of a fragment

Offsets from the start of the page; pointers are `0x50000000 | offset`.

| Offset | Meaning |
|---|---|
| `+0x10` | physics record; its `+0x20` is a type 6 bound holding all shapes, `+0x40` inertia (3) and mass, `+0x50` the same as 1/x |
| `+0x18` | the drawable, as in a `.zdr` but with a skeleton at its `+0x18` |
| `+0x20`, count `+0x34` | groups, 0x70 bytes each |
| `+0x28`, count `+0x36` | colliders, 0x50 bytes each |
| `+0x38` | extra data of chairs, gates, some pallets (not read yet) |
| `+0x60` / `+0x80` | centre of gravity / sphere round the drawable |
| `+0x90` | one 3x4 matrix per bone (count at `+0x10`) |
| `+0xBC` | force needed to set it loose: 500 on a chain-link fence, -1 on loose things (inferred from the values) |

**Group**: `+0x08` hash of the bone, `+0x10` bone number, `+0x14` first child, `+0x16` parent, `+0x18` number of children, `+0x1A`..`+0x1C` its colliders. From `+0x28` on come half floats, in what looks like GTA V's order (strength, force passed up, force passed down, joint stiffness, soft angles, restoring strength...). Strength is the first: -1 never breaks, 500 the joint of a road sign's post, 5 the plate on it.

**Collider**: quaternion, `+0x10` place relative to the bone, `+0x20` inertia, `+0x2C` mass, `+0x30` bound, `+0x48` group, `+0x4A` its own number.

**Bounds** are 0x70 bytes: `+0x10` type (1 capsule, 3 box, 9 cylinder, 13 box with round edges), `+0x14` radius of the sphere round it, `+0x20` half size, `+0x2C` margin, `+0x30` minus half size, `+0x4C` surface, `+0x60` inertia for 1 kg, `+0x6C` volume. Capsules and cylinders lie along y, as in GTA V.

The fourth number of every matrix row is `4*y - 3*z` of that row. It is only a leftover of the tool that wrote the files, but easy to write the same.

## Bones

Vertex slot 6 holds the four weights and slot 8 the four bone numbers. A model that hangs on several bones has the number of bones at model `+0x30` (byte), `+0x14` (u32) and geometry `+0x2C`, and at model `+0x31` `0x21` with skin, `0x20` without. All of them are 0 when there is a single bone.

The drawable's header inside a fragment is **0x110 bytes**, longer than that of a drawable on its own. The part from `+0xB8` on (`+0xB8` = 3, `+0xC8` = 1, a pointer at `+0xE8`) must be there, or the game faults while it turns file pointers into addresses (image+`0x4DA6315`). A bone's tag at `+0x4A` is GTA V's own hash: `elf(NAME) % 0xFE8F + 0x170`; its long hash at `+0x1C` is `joaat(name)`.

## How a road sign bends

`prop_am_sign_road_reg_feed_01a` has four groups in a chain:

1. the foot, which never leaves the ground
2. `Pole_Break`, strength 500: the post snaps here
3. `Pole_Bend`, never breaks, with restoring values set: the post leans here
4. `Sign_01_Default`, strength 5: the plate comes off

`frag.py` keeps this page as the mould for GTA V's signs. The post is cut at 0.05 m and 0.16 m, each piece goes to its bone, and the bones and shapes are moved to the size of the GTA V sign.

## Surfaces

The surface number is `18 + elf(NAME) % 32749`. Confirmed names in props: `METAL_SOLID_GENERIC` 6E3A, `METAL_HOLLOW_GENERIC` 7646, `METAL_SIGN` 505C, `METAL_SIGN_UPOLE` 295F, `METAL_SIGN_CPOLE` 1D33, `METAL_CHAINLINK` 774F, `METAL_RAILING` 1F06, `METAL_CORRUGATED_IRON` 3326, `WOOD_HOLLOW_GENERIC` 1875, `STRUCT_CONCRETE` 09E0, `GLASS_OPAQUE` 51D5. Told only from the props that use them: 15B8 solid wood, 437C plastic, 6423 cardboard, 25B9 rubber.

## Telling the game about it

In the map types (`.ztyp`) a fragment has asset type **1** at `+0x84` (a drawable has 2), and its asset key at **`+0x28`** instead of `+0x20`. The key at `+0x10` belongs to something the variants of a prop share, probably the texture dictionary; ours have their textures inside and leave it 0.

## GTA V's side

`cwx world2` with `CWX_PROPS=<regex>` writes each model once in its own space, plus `props.txt` with every place it stands. Lines `k` are bones, `j` groups, `c` parts with their mass, `h` shapes. In the ported area: 1,917 models at 171,887 places; 803 are fragments in GTA V already, 1,032 have only a shape, 88 have none.

## In the game

The first of GTA V's props made this way (barrel, round bin, road signs) load and stand in the game; pushing, bending and breaking still have to be tested. `one_prop.sh name x` loads a single one into the running game. From a hard disk a first load can take more than 5 s: wait long enough before calling it a failure.

## GTA VI's own props in the map

`make_props.py` puts GTA VI's fences, bins, dumpsters, barriers and litter in place of GTA V's (5,581 pieces). They are ordinary entities: flags `0x180090`, scale 1, no parent,
LOD distance -1 (the model's own), the turn stored inverted.

**An entity whose type is not loaded is dropped without a word.** The model may be in the archives, load by name, and even be created by a script: the map still needs its
*type record*. For these props the records sit in type files that come with Leonida's maps, and with Leonida off nobody loads them: the game knew 3 of 64 models.
`vi_types.py` collects the stock records (0xB8 bytes, asset type 1: they are fragments) and `make_vi_types.py` writes them into a type file of our own, unchanged except for
the extensions (emptied) and the number of the copy (+0xA0, +0xA8). After that the game knew all models that have a record.

`gmem.py` can ask the running game whether it knows a model (`Game().index(mm3_64(name))`): check this first when an entity does not appear.

Tested by walking into them: chain link, wood fence, warning board and dumpster stop the player; a bin and light barriers fall over.
No record was found for `prop_am_fence_barrier_metal_01a` .. `_01d`, `prop_am_barrier_warning_board_01a` and `_01c`.

What did not matter: the list of names at `CMapData` +0x58. Its length is repeated at +0x18 and +0x1C in all 6,780 stock maps looked at, so keep the three equal if it is ever changed.
