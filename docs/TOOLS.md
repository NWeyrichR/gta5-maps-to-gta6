# Tools

All of them are in `tools/`. The working folder is `D:\VC2VI` and the game folder is `C:\Users\nic\Desktop\vodka v0.4.13`: on another PC, change those paths at the top of the scripts. Python extras: `numpy`, `Pillow` and `capstone`.

## 1. Getting data out of GTA V

| Tool | What it does |
|---|---|
| `cwx` | C# program that uses CodeWalker. Modes: `world2` (whole map as text), `nodes` (traffic), `tex` (textures), `mesh` (one model). `CWX_LIGHTS=1` exports only the lights |
| `ny_split.py` | merges the exports and cuts them into 200 m tiles |
| `prep_all.sh` | runs everything that follows an export |
| `prep_interior.py` | picks the bank's pieces and opens doors and vault |
| `fix_alpha.py` | keeps thin branches visible from afar |
| `texpng.py` | sheet with the exported textures |
| `bc3a.py` | reads the alpha of a BC3 texture |

## 2. Writing GTA VI files

| Tool | What it does |
|---|---|
| `zdr.py` | reads drawables and writes loose RSC8 files |
| `v2vi.py` | encodes vertices, meshlets, shaders and textures |
| `ny_build.py` | builds the drawable of a whole tile |
| `vitex.py`, `vtile` | textures in the console layout |
| `ny_bound.py`, `embed_bounds.py`, `store_bounds.py` | make the collision, embed it in the drawable, store it uncompressed |
| `make_ny_ztyp.py` | registers the models |
| `mm3.py`, `hashname` | compute the 64-bit name, and go the other way |
| `make_far.py`, `make_hills.py` | far scenery and hills |
| `maptile.py`, `maptile_dump.py` | the island on the pause map, and the sea templates |
| `gen_script.py`, `gen_npcs.py` | write the game scripts with positions, lights and route |
| `ground.py`, `topview.py` | ground height and a view from above, without opening the game |

## 3. Building and installing

| Tool | What it does |
|---|---|
| `build_everything.sh` | everything |
| `build_all.sh`, `build_interior.sh`, `build_missing.sh` | tiles, bank, only the missing ones |
| `build_bounds.sh`, `embed_all.sh` | new collision; put the existing one back |
| `build_far.sh`, `build_far_bounds.sh`, `build_far_part.sh`, `build_hills.sh` | far scenery, its collision, only some parts, hills |
| `install.sh`, `run_game.sh` | copies to the game; copies, starts and continues the save |

## 4. Checking before opening the game

| Tool | What it does |
|---|---|
| `check_tiles.py`, `check_zdr.py` | read the drawables back and report faults |
| `check_bounds.py`, `find_holes.py` | consistent collision; visible ground without collision |
| `find_floaters.py`, `decode_tile.py` | pieces loose in the air |
| `meshlet_radius.py`, `meshlet_survey.py` | meshlet sizes; statistics of the stock ones |
| `bound_dump.py` | filters and materials of stock collision |

## 5. Testing in the game with nobody at the keyboard

| Tool | What it does |
|---|---|
| `game.ps1` | `start`, `enter`, `state`, `stop`, `key`, `hold`, `turn`, `wheel`, `shot`, `pan`, `steal` |
| `wait_game.sh` | waits for a line in the log, with a time limit |
| `goto.sh`, `views.sh`, `pano.sh` | pictures: with the player, with its own camera (the best one), all round |
| `drop_test.sh`, `drop_high.sh` | drop the player and say whether the ground holds |
| `corners.sh`, `find_edge.sh` | death zone test |
| `walker.sh`, `tour_shots.sh`, `hover.ps1` | pictures of a pedestrian, of a tour and of the pause map |
| `sheet.py`, `sheet6.py` | put pictures on one sheet |
| `tries.sh` | repeats a key press at every try of the test script |
| `luau/tests/` | tests of the lights, the hills and the driving |

## 6. Searching the game's archives

| Tool | What it does |
|---|---|
| `find_drawables.py`, `find_txd.py`, `find_embedded_tex.py`, `find_bounds.py`, `find_ztyp_with_names.py` | find and carve drawables, textures, collision and types in an RPF9 |
| `carve_meta.py`, `meta7a.py`, `survey_meta.py`, `ztyp_dump.py` | carve, read and list metadata |
| `rpf9_psin.py`, `decode_pso.py`, `pso_dump.py`, `pso_peek.py`, `pso_classify.py` | PSO files |

## 7. Studying the executable and the memory

These only read. The pause map plugin is what writes to memory.

| Tool | What it does |
|---|---|
| `dis_at.py`, `xref.py`, `callers.py`, `pdata.py` | in the file: code at an address, who uses a piece of data, who calls a function, where it starts |
| `gmem.py`, `memfind.py`, `memxref.py`, `fdis.py`, `sig.py` | in the running game: read, search text and numbers, find uses, disassemble, search patterns |

In `maps/sandy-shores`, faster ways to read the code of the running game:

- `codedump.py`: saves the code once, then finds every reference to an address (`x rva,...`), every use of an offset (`d lo hi`) and byte patterns (`b hex`) in seconds. The saved code is never put in this repository.
- `func.py rva...`: prints whole functions, found by the table of functions.
- `script_areas.py`: lists the game's named areas.

`catch.py` attaches as a debugger and prints where the game crashed. `sdis.py` disassembles the file, following jumps.

### Night lights

`make_lodlights.py`, `lodlight_check.py`, the other `lodlight_*.py`, `ipl_state.py` and `namefor/`: see [LIGHTS.md](LIGHTS.md).

- `find_callers.py rva...`: every call or jump to a function
- `xref_state.py rva...`: code that refers to an address
- `dis_strings.py rva before after`: disassembly with the strings it refers to

### Sandy Shores only (`maps/sandy-shores`)

| Script | What it does |
|---|---|
| `find_frags.py`, `frag_show.py`, `frag.py`, `make_props.sh` | list GTA VI's fragments, show one, turn GTA V props into fragments, write their types ([PROPS.md](PROPS.md)) |
| `make_scenarios.py`, `make_animals.py` | GTA V's scenario points, and the animal places out of them ([LIFE.md](LIFE.md)) |
| `make_roads.py`, `road_rules.py` | GTA V's roads in GTA VI's format ([ROADS.md](ROADS.md)) |
| `flag_places.py` | where GTA V's cloth flags hang: `gen_map.py` puts GTA VI's waving flags there with GTA V's picture. The sheriff's flag was seen waving; the US flag at 4271 3841 was not visible yet |
| `cables.py`, `sample_shader.py`, `who_names.py` | GTA V's wires as GTA VI's own ([WIRES.md](WIRES.md)); finding stock files by shader or name |
| `wire_types.py`, `wire_overlay.py`, `wire_overlay.ps1` | stock wire records against ours; where every wire should be, drawn over a screenshot |
| `water_slots.py`, `water_heights.py` | check the water table of the running game ([WATER.md](WATER.md)) |
| `tour.sh`, `burst.sh`, `photo_tour.luau` | one picture, or six, at each place of a list |
| `find_shader.py` | which stock props use a shader, and where its record is |
| `tex_names.py` | names of the textures in the game's files |
| `maptile.py` | the pause map; land borders are now rounded (built, not looked at in the game yet) |
| `try_tiles.sh`, `watch_start.sh` | install a few new tiles and start the game, watching whether it survives |
| `pause_build.sh pid` | holds a long build while the game is open |
| `tests/` | scripts dropped into `scripts` for one test: crime and police, death, start camera, zones, roads. `death_test` kills the player on purpose: take it out afterwards |

## 8. Old experiments

Kept because they show how each answer was found: `make_test_zmap.py`, `make_test_ztyp.py`, `zdr_variants.py` (which packing the game takes), `v2vi_bisect.py` (why the mesh was invisible), `bits.py`, `only.py`, `grid9.py` (which piece vanishes), `fix_boxes.py` (order of the boxes), `stream_part.luau` (copy of the streaming code), `show_all.luau` (shows every piece).

## Plugins

| Folder | What it does |
|---|---|
| `plugin/vc2vi_map` | the island and its names on the pause map, and the box of the light files. In use |
| `plugin/vc2vi_bounds` | enlarged the box of a stock object. Retired once the `.ztyp` worked |

## The method that solved the most

1. Take a stock file that works.
2. Replace **one** part of it with ours and test it in the game.
3. When it breaks, the replaced part is to blame. Compare the bytes with many stock files until one rule fits them all.

This is how the packing, the vertex layer, the position and the first meshlet field were found.
