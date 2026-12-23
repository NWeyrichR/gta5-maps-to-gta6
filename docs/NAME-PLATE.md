# The name of the place above the minimap

GTA VI shows the name of the district on a plate above the minimap. Ours are shown by the game itself, on the same plate: nothing is drawn by a script. Build 1.0.2.1.

![Trevor's Trailer](photos/plate-trevor.jpg)

## How the game does it

- The world has **script areas**: table of `{u32 id, pointer}` at `image + 0xAB5D230`, capacity at `0xAB5D228`. An area has a name (+0x10), an id (+0x14), a shape (+0x18) and a list of parts (+0x24 count, +0x28 list).
- A part of kind `0x91` (vtable `image + 0x653F780`) is a name: +8 the text key, +0xC a description, +0x20 a type from 0 to 10.
- `image + 0x3CB9800` picks, for each type, the **smallest** area the player is in, and tells the interface.
- **Type 9 is the plate.** 3, 4, 5, 7 and 8 were tried and show none.

## How ours are made

`MISC::_CREATE_SCRIPT_AREA "u32,u64->u32"` makes an area and `MISC::_APPLY_PRESET_TO_SCRIPT_AREA "u32,u32->b"` gives it its parts. The plugin (`make_areas` in `lib.rs`) adds one preset per name to the game's table of presets (`image + 0xAB5D1F8`; 881 of 2048 used), with a single part of type 9.

`plugins/vc2vi_areas.txt` holds one sphere per line: `x y z radius name`. Where two overlap the smaller one wins, so a shop shows its own name inside the town, and one large area covers what is left.

**The shape must lie at an address of the form 16n + 8.** The game copies it with an instruction that needs this. Given a VISE buffer, it crashed at `0x3C1C640`. A sphere is a pointer to `{+0x18: 0xD6B16E1E}`, then the centre at +8 and the radius at +0x18.

Texts that do not exist cannot be set with `VISE::_SET_TEXT_LABEL` (it returns false), so the plugin adds them, as for the names on the pause map.

`script_areas.py` lists all areas of the running game.
