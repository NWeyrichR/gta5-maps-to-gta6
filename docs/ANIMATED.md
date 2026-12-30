# Moving things of the map

How things that move by themselves work in GTA VI, and how we made San Andreas' moving signs, casino lights, falls, fountains and windsocks out of it. Everything here is static data: no script, no plugin code.

## A model that plays a clip for ever

Five things have to agree:

| Where | What |
|---|---|
| type record (block `82D6FC83`, 0xB8 bytes) `+0x7C` | the clip dictionary: joaat of its name |
| type record `+0x30` and `+0x68` | flags: `0x00080280` for a model whose bones move, `0x00080480` for one whose picture slides |
| type record `+0xB0` | **2**. 1 is a thing that stands still, 3 one with a body that moves. With 1 the clip is loaded and nothing plays it (every one of the game's own follows this) |
| clip dictionary | its own row in the archive, row type `0x43`, key64 of its name |
| placement | flags `0x00180090`, as every placement of the game has |

The clip is found by the drawable's name: it is called `pack:/<drawable>.clip`. Its key in the dictionary is 64 bits: the low half is the hash of the leaf name, the high half the hash of the folder or, without a folder, the key of the dictionary. So a dictionary that gets a new name needs every clip's key written again and the clip put into the bucket its new key asks for.

Tracks we use:

* `boneRotation`, `boneTranslation`, `boneScale`: the id is the hash of the bone's name; one value per frame, 30 a second.
* `shaderSlideU`, `shaderSlideV`: the id is a **channel**, 0 to 3 (the game reads four and no more), the value is in turns of the picture (1 = once across). A material says which channel it listens to in its constant `98C98378`: a float, -1 for none. This is how the game's own neon signs and screens run. The channel exists in the standard, cut-out, decal, see-through and shining materials, so any of them can slide.

Useful to know when looking for the fault: the script function that asks whether a clip dictionary exists wants the 32-bit joaat; those that ask about a model want the 64-bit key.

## Signs with moving parts (`signs.py`)

San Andreas keeps a model of several parts and an IFP file with the way of some of them. We make one skinned mesh of it: the still body hangs on bone 0, each moving part on a bone of its own. The points stay where San Andreas' rest pose has them, so a bone carries `W(t) * W(rest)^-1`. The mould is a turning sign of the game with four bones in a row, so three parts can move; the oil pumps have a fourth, which stands still.

The clip is written with openRAGE (`replace_animation`, `rename_clip`) by the small program in `maps/san-andreas/clipmake/` (it needs the patch that lies beside it). Run with one file only, it prints what a clip dictionary holds.

## Running lights (`neons.py`)

San Andreas moves the picture of a material (chunk `0x2B` before the clump, plugin `0x135` on the material). The same movement goes into a `shaderSlide` track, and the picture gets the game's material that shines by itself (effect `F119F925`).

The game mixes several frames into one to smooth its edges. A row of lamps that San Andreas slides by two pictures a second comes out as a red streak. So the light jumps from lamp to lamp and rests 9 frames on each, as on a real sign.

## Falling water

First try (`falls.py`, kept for what it found out): effect `735D2DE6`, the game's own material for falls. Nothing was drawn. The type still named the dictionary with the pictures of the game's own fall, which the game does not load for us; a see-through material without its picture is invisible, an opaque one is black. So: **test a new material opaque first**. We did not go back to this effect with pictures of our own.

What works: San Andreas' own picture in the see-through material `E3BA3129`, slid down by a channel like the lights (`WATER` in `neons.py`). Mind the scale in San Andreas' movement: -1 turns the picture over, and it then runs the other way.

## Fountains and windsocks

Some things of the game belong to types the game always holds, so a placement is enough. Asked with the function that says whether a model is valid: `prop_am_garden_jet_fountain_01a`, `vfx_water_fountain_geyser`, `prefab_am_anim_water_fountain_ripples_01`, `prop_am_windsock_01a` (its sock is cloth and follows the wind), `prop_am_barber_pole_01a`. San Andreas names its jets in the models (2dfx of kind 1, `water_fountain` and `water_fnt_tme`); `fountains.py` reads the places from there.

## Traps

* openRAGE's glTF reader read two sets of colours. The third was filled white without a word, and our falls were invisible. Read back what was written.
* The writer derives a drawable's box only for a rigid model. One that hangs on bones keeps the box of its mould, unless told otherwise.
* A dictionary's name keeps its length somewhere else: give the new one as many letters as the mould's.
