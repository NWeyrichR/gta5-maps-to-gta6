# The whole map of GTA V, area by area

Started on 24 December 2026 with the beach (Vespucci, Santa Monica). Work in progress: nothing of it has run in the game yet.

Order of one area, each step with its script in `maps/whole-map/`:

1. `pick_maps.py`: maps of every district, chosen by the archive they come from. Choosing by name dropped 104 good maps (`sm_` is Santa Monica, not Online).
2. `area_lists.py`: spreads the maps over parts of equal size.
3. `beach_export.sh`: the export. The city is much denser than the desert: four parts at once used up 16 GB of memory, two at once left 4.4 GB free at the lowest point. It waits for 5 GB before each part and keeps finished parts.
4. `beach_textures.sh`: new textures only. The beach has 6,850 textures, 2,708 of them already known from the north. GTA V's own HD copies are larger for 1,768 of the 4,142 new ones.
5. `beach_data.sh`: collision of the ground and of the objects, places of props, plants and rocks.
6. `remaster.sh`: the tiles, in two parts.

7. `export_part.sh beach all lod` and `slod`, then `far.sh`: collision and the versions seen from far away.
8. `beach_map.sh`: types, map files, checks, the stream folder. `use_beach.sh on|off` swaps the beach and the north in the game.

The plugin reads where the map lies from `plugins/vc2vi_where.txt` (`scenery x y z reach`, `ported x0 y0 x1 y1`). Before, the north's centre and 6,800 m were fixed in the code. The beach is about 7,700 m away and would never have loaded.

## Mistakes to avoid

- `make_far.py` cut off everything west of x 2200, so that nothing hung over Leonida. That is where the whole beach lies.

- The north's textures are shared as hard links. `fix_alpha.py` writes in place, so everything the north has is marked as done first. Otherwise the installed map changes too.
- `fix_magenta.py` paints pure magenta placeholders grey. It also hit `ah_pinkneon`, a real pink neon light. Names with "neon" are now left alone; check its printed list for each new area.

## First run in the game, 24 December 2026, 07:09

The beach loads from its own map files: 126 tiles, 690 files, 846 MB. 81 to 110 FPS at 1280x720 in eight places. The player stands on the ground everywhere the tour went. There were no people, lamps or ladders of the beach in it.

What was wrong, and why:

| Seen | Cause | Change |
|---|---|---|
| black holes instead of the sea | Los Santos lies where GTA VI has land, and the stock water table has no sea there | `make_sea.py`: GTA V's own shape of the sea inside its box, open sea outside; 632 cells, 978 pieces |
| cars in a row over the sand | they follow Leonida's roads | `make_roads.py`: 24 squares with GTA V's roads, 1,656 squares round them emptied |
| grey balls on the palms | `vb_ca_prop_tree_reflprox_*`: GTA V draws them only in reflections | `cwx notdrawn` lists entities with the flags only-shadow, only-reflection, only-water-reflection, only-mirror (14 here, 22 in the north); `not_drawn.py` leaves them out |
| bare floor on the pier | `v_65_main_ext3`: the city as seen out of an interior's window, made of far versions, lies on the real floor | same list, by name |
| the first far versions were empty and passed the check | the export wrote one file per tile, `make_far.py` reads `mesh.txt` | far exports without `CWX_TILES`; a folder with no file now fails `check_end.py` |

The second run at 07:46 showed the sea, the marina, the pier in the water, no cars on the sand, no grey balls and the planks of the pier. It ran at 80 to 124 FPS.

### Numbers for many pieces of water

The game has one visibility bit per piece for the stock pieces only, so new pieces must use stock numbers. The open sea at the edge gives 272 of them, too few for 978. Now the numbers of the cells that are replaced are used again, if their entry in the side table is -1. Of 7,216 stock pieces, 5,789 have -1.

### The save notice stops the game

In the first tour the game showed "could not autosave" and waited. Nothing of ours writes saves, and the cause is not known. Enter closes it; the R shown on screen did not work with sent keys.

### Replacing roads: before the game loads them

Three starts of the game ended in a crash (`0x35EE372`, `0x35EE00F`) until the order was right. A loaded square of roads must never be replaced or taken away: cars on it keep numbers of its links. In the north this never showed, because Leonida's own squares there are far from the start of the save. Now `early_roads()` in the plugin takes the squares off the game's list as soon as that list is complete (same length four times, 100 ms apart). Log: "756 of 784 road region(s) of the game taken off its list while loading; 0 of them loaded already". A square that is loaded all the same is left alone. `check_roads.py` checks a `roads.bin` (ids, ends at junctions, way back); it was clean in all three crashes, so the data was not the cause.

### Canals, pools and fountains

GTA V's `water.xml` has nothing for the Venice canals. Their water is a model with the shader `water_river`; pools use `water_poolenv`, fountains `water_fountain`, the foam on the beach `water_terrainfoam`. The tile builder leaves all of them out, so the canals were dry.

1. `water_models.py beach` collects these triangles, `water_sheets.py` puts together what touches: 25 sheets.
2. `make_canals.py` turns each into rectangles of the water table (squares of 4 m, small pools 1 m): 582 pieces. The rim reaches under the bank.
3. In GTA V the canals lie at -0.5 and slope up to the sea's 0. A piece of the water table is level, so all of them lie at the sea's 0.3 here. The banks are at 1.1.
4. `make_sea.py canals` adds them: 1,560 pieces.

GTA V also has a sheet of collision at the height of rivers and canals (composite flag bit 27, `0x8000000`). `v_bound.py` had made solid ground of it: one would have walked on the canals. It is left out now, 228 triangles in 17 tiles. **The north has the same fault** in 17 tiles with 4,312 triangles; not rebuilt yet.

### Grey houses for a few seconds

After a jump of several hundred metres the houses and hedges are grey for some seconds, then the textures are there. Seen at the canals: grey after about 5 s, right after about 15 s. Nothing is missing in the files.

### Traffic

The roads alone bring no cars: the game's own spawners are Leonida's and are left out. As in the north, `vc2vi_npcs.luau` decides how many there are. `gen_npcs.py` for the beach takes the height of the road from the collision (`ground.py`) instead of from models with "road" in their name; on the beach's own streets nearly every point has ground now.

Swimming in the canal at 1270 -960 is confirmed in the game (`IS_PED_SWIMMING` true, height -0.06).

The first run with traffic had no cars: `vc2vi_npcs.luau` works only inside a box with the north's coordinates. `gen_npcs.py` now replaces the box, the depot and the models for the beach and stops if one of them is not found in the script. Cars: 18 of the 27 classic names that `IS_MODEL_A_VEHICLE` knows; people: ten of the game's own beach and street models.
