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
