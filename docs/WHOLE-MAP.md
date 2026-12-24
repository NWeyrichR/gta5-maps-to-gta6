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

The changes are built but **not seen in the game yet** at the time of writing.

### Numbers for many pieces of water

The game has one visibility bit per piece for the stock pieces only, so new pieces must use stock numbers. The open sea at the edge gives 272 of them, too few for 978. Now the numbers of the cells that are replaced are used again, if their entry in the side table is -1. Of 7,216 stock pieces, 5,789 have -1.

### The save notice stops the game

In the first tour the game showed "could not autosave" and waited. Nothing of ours writes saves, and the cause is not known. Enter closes it; the R shown on screen did not work with sent keys.
