# 3D pause map

## The format

The pause map is a grid of 1024 m tiles, each one a drawable dictionary `.zdd` (RSC8 version 0xB1).

- **Name**: `minimap_n05e05_3d01_water_std`. `n05e05` is the tile with y from 4096 to 5120 and x from 4096 to 5120. South and west use `s` and `w`.
- **Layers**: `3d01_water_std`, `3d01_terrain_std`, `3d01_routes_std`, `3d01_buildings_std`, `3d01_buildings_individual`, `3d01_reflections`.
- **Parts inside the file**: key = joaat of the name, for example `maptile_3d01_terrain_std`, `maptile_3d01_routes_ab_std`, `maptile_3d01_routes_rail_std`, `maptile_3d01_buildings_std`. Each layer looks for **its own keys** in the file it was given.
- **Vertices**: position, colour, normal and a 4-byte code that picks the colour from a palette. We use `28000028` sea, `00050000` building, `0a23000a` road, `14280014` rail, `28050028` grey terrain with relief; `3c05003c` is plain white, without shading.

## The grid in memory (build 1.0.2.1)

- Pointer to the layer manager: `image + 0x74572B0`.
- Each layer: +0 list of cells, +8 and +0xA count (504), +0x20 settings (name at +8).
- 24 rows from **north to south** and 21 columns from west to east. `row = 12 - floor(y / 1024)`, `column = floor(x / 1024) + 14`.
- Each cell: +0x20 file index (low 22 bits, `3fffff` = none), +0x28 row, +0x2A column, +0x30 loaded dictionary.

## Why it needs a plugin

The grid looks the names up once, at start. A name that exists only in the mod is registered later, and its cell stays empty. Where the island is, the game only has sea files.

So `tools/maptile.py` puts terrain, roads and buildings **inside the sea file** of the same cell, and the plugin `vc2vi_map.asi` makes the empty layers use that file. It only writes to cells without a file, checks the game version first and logs everything to `plugins/vc2vi_map.log`.

`maptile.py --swatch` draws 18 squares with colour codes south of the island, for picking colours.

## Names written on the map

The names use the game's own labels: font, size and zoom are the stock ones, with no marker. To change or add a name, edit `plugins/vc2vi_labels.txt` and restart the game:

    <style> <x> <y> <z> <name>

- `far`: large letters, seen from far away (the style of the game's own Vice-Dale label)
- `town`: town
- `area`: neighbourhood
- `spot`: a single place, seen up close

How it works (build 1.0.2.1):

- Label list: pointer at image+0x74572D0, then +0x199D0, then +0x20. In that object, +0x88 is the list and +0x90 the count (137 in stock).
- Each label has 0x40 bytes: +0 two pointers to the resolved style, +0x10 text key, +0x14 style, +0x20 position (x y z x).
- The game reads the list again every frame and makes **one label per text key**. A repeated key does not show.
- Texts: image+0xAB4449C (count), +0xAB444A0 (ids), +0xAB44480 (groups), +0xAB44380 (files). Each table has groups of 0x110 bytes: 16 control bytes and 16 times key + pointer to {vtable, text}. The plugin uses free slots.
- `tools/memfind.py` searches the game's memory for text and numbers; `tools/sig.py` searches and disassembles code.
