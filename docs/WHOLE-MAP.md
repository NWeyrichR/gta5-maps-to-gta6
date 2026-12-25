# The whole map of GTA V, area by area

Started on 24 December 2026 with the beach (Vespucci, Santa Monica). It runs in the game, with sea, canals, roads, traffic and people. The neighbouring districts are next.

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

**Correction, with the canals (1,560 pieces) none of our water went in.** One square of 512 m holds 279 pieces of canal and needs that many numbers in a row; with only the -1 numbers there is no such run, `apply_water` gave up, and nothing was logged. What showed it: a street at 1439 -1085 lay under a lake of Leonida (z 6.125), and the player swam in it. The note further down that swimming in the canal was confirmed therefore does not prove our canal pieces.

Now all numbers of a replaced square are free, those of its lakes too (runs of 320 and 281), and their entries in the side table are set to -1. When the water cannot go in, the log gives the reason as a number.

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

### Grey houses

After a jump of several hundred metres the houses and hedges are grey for some seconds, then the textures are there. Seen at the canals: grey after about 5 s, right after about 15 s. Nothing is missing in the files. **Correction:** it is not always a matter of seconds. In other places roads and kerbs stayed without a picture for more than a minute, see "Open: roads lose their texture".

### Traffic

The roads alone bring no cars: the game's own spawners are Leonida's and are left out. As in the north, `vc2vi_npcs.luau` decides how many there are. `gen_npcs.py` for the beach takes the height of the road from the collision (`ground.py`) instead of from models with "road" in their name; on the beach's own streets nearly every point has ground now.

Swimming in the canal at 1270 -960 is confirmed in the game (`IS_PED_SWIMMING` true, height -0.06).

The first run with traffic had no cars: `vc2vi_npcs.luau` works only inside a box with the north's coordinates. `gen_npcs.py` now replaces the box, the depot and the models for the beach and stops if one of them is not found in the script. Cars: 18 of the 27 classic names that `IS_MODEL_A_VEHICLE` knows; people: ten of the game's own beach and street models.

### Traffic on the beach, and a crash

With the box corrected, cars drive through Vespucci by themselves at 7 to 11 m/s, turn at corners and queue at the junctions; people walk at 2 m/s on the pavement. Cars placed in alleys and car parks (class 7) never set off: the game's drivers do not start there. `gen_npcs.py` marks those pieces, so only people appear on them.

`VEHICLE::GET_CLOSEST_VEHICLE` can end the game. The function that decides whether a vehicle counts (`0x4BEBA70`) looks up the vehicle's object by its id (+0x9C) and reads field +0x650 of it without asking whether there is one. A vehicle that is just being made or taken away has none: the native fails at `0x4BEBB60`, and a moment later the game ends itself on purpose (`0x29E0880`, which writes to address 0). Seen once, in a test that calls the native 121 times per picture, but the traffic script uses it too. The plugin now leads this function through `counts`, which leaves such a vehicle out.

`city_drive.sh` lets the game drive the player through the city for three minutes and takes a picture every 10 s: a test of roads, traffic, textures and collision as in normal play.

**Correction.** The car count in the tours before this used model `0` instead of `"0x0"` and always gave 0. The traffic script did not run then, so the conclusion was right, but that number proved nothing.

The next drive, with `counts` in place, did not crash in two minutes. Somebody on foot pulled the player out of the car, so the city reacts as in the stock game.

### Lamps

`make_lodlights.py` writes the beach's 5,778 lamps into the same pair of light files as the north's; all checks of `lodlight_check.py` pass. The script that fills in the lamp around the camera looks at all lamps in the north; with thousands it sorts them into squares of 100 m and looks at nine squares. Not seen at night yet.

### Roads without a picture: the hard disk

At 1300 -1146 asphalt and kerb had no picture at all for more than a minute, with the player's own camera, while pavement, walls, bins and road markings were right. The same road was right a few minutes before. It is not video memory (5.9 of 8.1 GB in use). Known so far:

- In the game's list of a pool (`image+0x929CF20`), the 8 bytes per texture are pages u32, pool u8, state u8 and **a place number** u16, given in the order of first use. An earlier note here called it the number of users. About 4,080 places were taken.
- `0x4F66AC0` finds that record by key.
- With `vc2vi_debug.txt` the plugin now writes every read of our textures to `vc2vi_reads.log`; `tex_reads.py` shows it by texture.

### Test rides

`city_ride.luau` moves the player along V's streets at 12 m/s (path from `ride_path.py`) and takes a picture every 12 s; it needs no car and nobody can stop it. The path must keep to squares that are ported: outside them there is sea, or black ground with parked cars on it.

`WATER::GET_WATER_HEIGHT` with a guessed signature closed the game (it writes to an address given to it). Signatures of natives must be looked up, not guessed.

### Ladders

`cwx ladders` is back in the exporter (`cwx_Program.cs`; it was missing from every build that was kept). On the beach 321 entries in GTA V's maps are 106 ladders on 22 tiles; `make_ladders.py` puts them into the tiles' types as in the north. In the map since the build of 09:13, not climbed yet.

### The search for a car, second fault

`GET_CLOSEST_VEHICLE` failed once more, one level higher: `0x4AAD3A0` looks up a record by the vehicle's id (`0x4EB3780`) and reads +8 of it even when there is none (`0x4AAD563`). `suits` in the plugin gives "does not suit" for such a vehicle.

### How the game counts the users of a texture

- `image+0x9C3E108` points to the slots, 16 bytes each: resource, u16 users, u16, state bytes. The slot number is the top u16 of the texture's 8 bytes in the pool list.
- `0xE9BE0(record, n)` adds n to the users (and makes the resource for the first one), `0x108700(record, n)` takes n away and gives the texture up at 0. `0x4E3C8A0(slot)` gives the number that shaders use.
- Materials of models count 0x20 each, so one texture can have at most 2,047 of them in 16 bits. The user at `0x37790` counts 0x400, at most 63.
- `tex_slots.py` shows the slots of the running game, `tex_life.py` the reads of one texture over time, `calls_with.py` the callers of a function with the values they pass.

### Why streets stayed without a picture

It was neither the number of slots nor the number of users (im_road_001 had 2 to 14). The four state bytes of a slot tell it: +0xC is the level that is wanted, +0xD the level that is there. Where the asphalt was plain, all its textures stood at `1, 0, 0` for half a minute: the first level asked for, nothing there. Where it was right they stood at `4, 4, 4`.

`tex_queue.py` measures the wait. With the player standing still: ours half of them longer than 3.17 s, up to 7 s; the game's own 0.06 s.

Our data was a file mapped into memory and given to DirectStorage as a source in memory. On the hard disk each 4 KB of it was a page fault of about 17 ms, one after the other, inside the copying of DirectStorage. At walking pace the queue kept up, at the pace of a car it never did. On an SSD this is hardly seen.

Now:

- the plugin opens `<k>.bin` with the game's own DirectStorage factory when the game opens the pool, and a request for our data is led to that file. It is read as the game's own files are.
- `make_low.py` writes the first level of all textures (4 KB, 64 KB for the large formats) into `<k>.low`, 181 MB for the beach and the north's textures together; the plugin keeps it in memory. Run it after `make_pool.py`.

A limit for the whole map, not reached yet: a record holds the place of a texture in 21 bits of 4 KB, so a pool can be 8 GB long, the game's own data included.

### Still plain in places: loose models are not known to have textures

With the reading fixed, a wait lasts 0.07 s, but at 1165 -1227 the asphalt stayed plain for as long as one stood there. No limit was reached (4,100 of 4,758 textures, 1.6 of 6.2 GB) and the waiting lists were empty: nobody asked for them.

**The cause.** GTA VI does not look into a model to learn which textures it streams. The index of the package (RPF) holds that list for every model, as attribute `0x97C27D974803FFEC`. The chain, all read from the game (build 1.0.2.1, addresses from the image base):

1. `0x258E220` registers a file, then `0x518C3E0` (handle, entry, device) looks for the list. Only a package is asked (device `+0x1D8` answers 9). If there is one, the file's bit is set in a table of the texture manager: `0x98CC308`, 16 bytes per module: bits, words, count.
2. When the type is made, `0x50E6230` reads that bit and sets `0x10` at **+0x98** of the type in memory.
3. The entity's node in the scene then has `0x40`, which is bit 43 of the marks in the list of visible things (`0x940BFF0`, 0x20 bytes each).
4. `0x2200FC0` fills the manager's lists. It passes by everything without bit 43, except kinds 3 and 4 (mask `0x18` at `0x7129300`; kind 4 = objects, types with flag `0x20000`).

VISE registers loose files through the game's `RawStreamer`, which is no package and has no index. So our buildings (kind 1) never got the bit. Their textures were put into the table once, when the model was loaded, and dropped after about 500 frames. Those that did work had `0x20000` left over from the template of the type file and counted as objects: that is why it looked random.

**The fix.** The plugin follows `0x518C3E0` and sets the same bit for files of the `RawStreamer` (`listed` in `lib.rs`; the log says "loose models are known to have textures"). Everything after that is the game's own work.

Measured at the same spot: before, no visible model of ours had bit 43 and every texture of tile 9 -53 was missing; after, all of them have it, and of the textures of that tile only a few names are not registered. A ride at 12 m/s and a drive through the streets had pictures everywhere, at 84 to 124 fps.

**How it was found**, for the next time:

- Compare with the game's own city: `stock_look.sh x y z` starts GTA VI without our map and reads the same lists. Every building there had the bit but a few.
- `bit_split.py` compares two groups of entities bit by bit, `bit_types.py` prints their types. They must be run while only one of the maps is loaded, or one has to know which entities belong to whom.
- `ZSPLIT=1` with `make_ny_ztyp.py` builds four variants of the type fields in one go; `split_seen.py` shows which did what. It ruled out the texture name (+0x74) and the physics name (+0x80, it sets `0x20` at +0x84).
- Ideas that were wrong: a memory limit, clashing material keys, the type flag `0x80`, the flags of the placement (ours were right already).

The tools: `tex_items.py`, `tex_mats.py`, `tex_trace.py`, `tex_wish.py`, `wish_files.py`, `record_files.py`, `visible.py`, `stock_types.py`, `stock_fields.py`, `find_bytes.py`, `refs.py`. With `vc2vi_debug.txt` the plugin writes who makes items (`0x2EAEB0`), new materials (`0x52F42A0`), wishes (`0x254250`) and records per entity (`0x62B9E0`).

**Open:** the ground ends where the neighbouring districts begin.

### Adding a district next to a finished one

The export cuts its area by tiles of 200 m, not by district, so a tile on the border holds pieces of both. The second area is exported **with the same box** and only its own maps; its parts are then read together with the first ones.

1. `area_lists.py <area> <parts> <box> <districts>`, then `export_area.sh <area> <parts>`. Little Seoul and Rockford Hills (238 maps, 26,767 entities) took 7 minutes in three parts.
2. Name of the area behind the others in `out/areas.txt`, then `city_parts.sh`: all parts appear as `extract/city0`, `city1` ... and `AREA=city` reads them as one area.
3. `add_textures.sh <area>`: only new names are added. The key of a texture in the pools comes from its name, so finished tiles keep working after the pools are made again.
4. Build only the tiles the new area touches: here 48 new ones and 14 on the border.
5. `finish_area.sh`: collision, far versions, lamps, roads, people, ladders, types and map files, all areas together. It stops at the first error; old files go to `out/old_*`.

Lists that must be made again with every area, or the new part is silently missing or stops the build: sizes of the plants (`model_sizes.py`), ladders (`cwx ladders`), the list of maps for objects (`extract/props/maps.txt`), the lamps (`extract/city_lights.txt`).

Result of the first joined area, 24 December 2026: 174 tiles, 1,072 files, 1.5 GB, 206 ladders, 14,568 lamps, 13,244 road nodes. The game runs at 56 to 93 fps on the beach streets while driving and 64 to 92 in Little Seoul. The empty edge has moved to the motorway towards the centre.

The chain was stopped twice for low memory, both times shortly after the HD textures began to be read. That step is not to blame: measured alone from start to end (`mem_watch.ps1`) it used 0.9 GB at most and 8.5 GB stayed available. What filled the memory is not known yet. All steps go on from where they stopped.

## What grows with the city (24 December 2026)

With the centre (236 tiles, 1,721 files, 555 ladders, 29,626 lamps, 160 roads) three things that were fine for one town no longer were:

- **Traffic script**: it read all roads at the start, passed the 16 MB a script may use and was stopped. Each road's text now carries its box, and only roads within 500 m are read.
- **Near lamps**: the same. One text per square of 100 m, read when the camera comes near.
- **Standstills of up to 20 s after entering**: not the scripts, although the log says `vise-luau`. Timing every native call showed `SET_ENTITY_HEALTH`, the signal by which the script tells the plugin that the player is on our map. In answer the plugin enters our collision files into the game's list, and asked Windows about the memory for every letter of every file name. Now it asks once per block of files and once per name. It writes `slow signal:` to its log if an answer still takes more than 50 ms. (Result in the game: the longest standstill went from 10 to 20 s down to 2.5 s with the first version and 0.9 s with the second, which also remembers the stretches of memory already found readable. About twelve goes of 0.5 to 1 s each remain at the start.)

`gen_npcs.py` now gives the same roads every time. Before, ties were broken at random, so the ground heights had to be looked up again on every run.

## Interiors: seen, but without a floor (24 December 2026)

A car pushed into the car park at 2419 -581 fell into the void, although floor and walls were drawn. Car parks, underground stations, road tunnels, barbers and offices are *interiors* in GTA V: 76 places so far.

- The exporter puts an interior's models in the world and prints its place (`interior <name> in <map> at ...`).
- The collision file of an interior is in the interior's **own** coordinates, round 0 0 0. `v_bound.py` took it for world coordinates, so the floors of all interiors lay on one heap round 2400 150, as walls nobody can see, and the interiors themselves had none.

`interiors.py` collects the places from the export logs, `v_bound.py` puts the file at each of them. Files in own coordinates that stand nowhere (versions of the online game) are left out. `redo_bounds.sh` builds only the tiles that differ from the last run, in a folder of its own; `take_bounds.sh` installs them. 57 of 268 tiles changed. `stand_in.luau` put the player into six of them (three car parks, two tunnels, a barber): the floor held in all.

### A bank without walls: files a patch emptied

Near 2419 -581 a car fell out of the world. It looked like a gap in the service road; it was the dead space behind the wall of the bank, and wall and plaza were drawn but not solid (`wall_between.py`, `mesh_floor.py` and `hole_map.py` show this without the game).

GTA V keeps several copies of a file and the newest counts. Update `patchday2ng` holds nearly empty copies of a few collision files: `dt1_03_0.ybn` 565 KB in the original, 8 KB there; also `dt1_19_0.ybn` and a piece of the motorway, `fwy_04_0.ybn`. The extractor (`cwx bounds`, `cwx_bounds_Program.cs`) now keeps the copy before when the newest has less than a third of its size. That touched 12 files and 24 of our tiles.

### Map pieces that scripts switch on

`pick_maps.py` leaves out 324 maps that GTA V's scripts switch on and off, because most show a mission. Some are the everyday city: the lid of the plaza (`dt1_03_gr_closed`), closed fronts, old billboards. `NORMAL` in `area_lists.py` names the ones we take; the choice is from knowledge of the single player story before its first mission, not read from the scripts. 36 maps were taken. In the game the player stops at the wall of the bank and stands on the plaza and on the lid (`bank_test.luau`); the ferris wheel is on the pier.

## Leonida's cars under the ground (24 December 2026)

GTA VI goes on parking cars along Leonida's streets, at height 2 to 4, while our streets are at 30. A camera under our ground (`close_look.sh` with `PLACES`) shows hundreds of them in Rockford Hills.

**What works**, every frame:

- `SET_PARKED_VEHICLE_DENSITY_MULTIPLIER_THIS_FRAME`, `SET_VEHICLE_DENSITY_...`, `SET_RANDOM_VEHICLE_DENSITY_...` and `SET_AMBIENT_VEHICLE_RANGE_MULTIPLIER_THIS_FRAME`, all `"f32->"` with 0;

and now and then `SET_ALL_VEHICLE_GENERATORS_ACTIVE_IN_AREA "v3,v3,b,b->"` with false over the whole map. All five were used together; which of them is needed was not tried. The names come from the list in [rykers-mod](https://github.com/rykerrrrr/rykers-mod) (GPL-3.0; names only, no code taken). `no_leonida_cars` in `vc2vi_npcs.luau` does it. The cars our own script makes are not touched.

They only come or go with a new visit to the place. Frame rate at 1790 -95, going away and coming back before each count (`parked_fps.luau`): 51.9 and 51.0 with them, 53.0 and 53.7 without.

A few more, five to seven near 1768 -250, are real vehicles of the story's scripts (inferred: population type 8, and they came back after deleting with our script off). The switches do not reach those; `clear_below` deletes an empty script car that is not ours and more than 12 m below the player.

**The mistake on the way:** the first tests counted with `GET_CLOSEST_VEHICLE`. It sees only the few script cars, not the parked ones, so every switch and every file left out (`ai/carparks`, `gameshape_extra/vehiclegen_*`, `ai/vehiclepoints.meta`, `gameshapes/americas_vault/`) seemed to do nothing. What those files do to the parked cars was not looked at again. Look at a picture before trusting a count. One result stands: without the whole of `gameshapes/` the game never leaves the loading screen.

## Airport and port (24 December 2026)

`area_lists.py south 5 1,-65,24,-42 airport_01,port_01`, then `BOX=-3000,-3650,1500,1050 whole_area.sh south 5`: 179 maps, 68 minutes without a stop, no model missing. The map is now 318 tiles, 2,414 files, 3.7 GB, 393 collision files, 61 road regions with 25,851 nodes. One collision tile, 20_-48, is left out on purpose: it holds only the sheet of water of a canal. Pictures from runway, terminal, container port and oil port are complete; the longest standstill after entering was 0.9 s.

**The traffic stopped dead.** On the bridge near 2690 -2500 cars stood in the lane for good. The traffic script had been stopped by VISE: `Luau execution budget exceeded`, a callback may take 120,000 steps. Every 600 ticks a report for the log looked up the place of every car on its road, three times each, all in one tick. With the longer roads of the south that was too much. The report now handles one car per tick. When cars stand still, look for `on_tick handler stopped` in `vise.log` first.

## Hollywood, industrial area and San Pedro (24 December 2026)

`area_lists.py east 7 1,-65,27,-40 hollywood_01,indust_01,indust_02,sanpedro_01`, then `BOX=-3000,-3650,2200,1200 whole_area.sh east 7`: 466 maps. The map is now 376 tiles, 3,065 files, 5.0 GB, 442 collision files, 156 roads (179 km), 1,849 ladders. One model is missing, `des_smash2`; not looked into yet. Pictures from all three districts are complete.

**Memory.** With 16 GB the chain was stopped twice for low memory. `JOBS=2` in front of `whole_area.sh` or `finish_area.sh` halves the workers. The second stop came just after `v_bound.py split`, which loads the collision of all areas at once and is the likely cause (not measured); `FROM=vb finish_area.sh` goes on after it. It has to be split by region before the map grows further.

**No cars at all** after the traffic script was reloaded many times in one session (`car: gave up at step car`). After a fresh start 11 cars drove in the same street. Test script changes with a restart, not with a series of reloads.

## The hills, first part (24 December 2026)

`cityhills_01` (229 maps): the map is now 521 tiles, 3,846 files, 6.1 GB, 604 collision files, 157 roads (194 km). Pictures from four places are complete (105 to 120 FPS once loaded).

- **More than 36 parts.** `city_parts.sh` goes on with `city_0`, `city_1` ... and the builders read `city*`.
- **Memory.** `v_bound.py split` now collects its tiles on the disk. Same 442 files, byte for byte, with 1.2 GB at most.
- **Negative columns.** West of V x -3200 the tile numbers are below zero (Chumash pier). The names keep the sign, `vc2vi_vb_-1_m41`; every pattern that reads names needs `-?\d+`. The models of that strip were cut off by the tile box and come with the next part (`<part>.strip` = a box of its own).

### The game stops while loading: 400 open loose files

One of two starts ended with an `int3` at `0x968724`. The streamer for loose files (object behind `0x7BC7FC0`) has a table for its open files: number of slots at `+0x18` (400), pointer at `+0x20`, 0x18 bytes per slot, first word -1 = free. `0x9686D0` looks for a free slot and stops the game when there is none. The game has few loose files of its own; all of our map is made of them.

Every user found takes size and place from the object, under the lock at `0x7BC7FA0`. The plugin therefore puts a table with 4,096 slots in its place (`more_files` in `lib.rs`). `raw_slots.py` counts the slots in use; the most seen in short samples during one start was 220, so the full table itself was not observed, only the stop it leads to. One start with the new table went through.

## The hills, parts two and three (25 December 2026)

`cityhills_02` with the Chumash pier, then `cityhills_03`: 852 tiles, 5,573 files, 8.8 GB, 941 collision files, 158 roads (241 km). Built one after the other by `tools/hills.sh` without a stop.

### The game stops at 32,768 objects in one map file

With both parts in, the game stopped while loading: write to address 0 at `0x5235FD7`. The map up to the first hills had started well.

When a map file loads, `0x5235D30` sorts all its objects **and** instance lists into five lists. The memory for them comes from a block that is shared by all five. When a list does not fit, its pointer stays 0 and the function still writes through it. At the stop it was at number 24,044 of 39,011: the first plant list, just after the 24,043 objects.

| Map | Objects + plant lists | Bytes for the lists | Starts |
|---|---|---|---|
| hills, part one | 20,723 + 8,460 | 233,464 | yes |
| hills, part three | 24,044 + 14,967 | 312,088 | no |

The numbers fit a block of 256 KB, 32,768 entries. The size itself was not read from the game.

**The way the game does it: many small files.** GTA VI ships about 131,000 map files (`map_scan.py`), so the ported map now has one chain (near, far, coarse) per square of 1600 m.

- `map_family.py` reads the parent of every stock map, `map_chains.py` finds the chains that only load on request, `chain_test.py` keeps those with the same layout as the one used so far: 96. The whole of GTA V needs about 50.
- `find_names.sh` finds a file name for each key (three per chain, about half a minute each).
- `gen_map.py` spreads everything over the regions and writes `vc2vi_maps.txt`: which file lies where. The plugin reads it and gives each file its own box and reach. Without that list it works as before, with one chain.
- The simple tiles and the blocks of all regions stay loaded. Full tiles, small things and plants load only within 800 m of their region.
- What has no simple version moved from the near to the far file. Otherwise it would vanish with its region.
- The stock object that stays as entity 0 is put 300 m below the ground.

The fullest file now holds 7,824 entries.

**The packages have to be there.** With `vc2vi_level.txt` most of Leonida's packages are left out, and the stock maps inside them are gone too: of 131,000 only 4,596 were left, and 11 of the 96 chains. The first start with regions therefore showed nothing but the sea. 19 `*_metadata.rpf` packages (lists only, no models) are now kept with `!` lines. `chain_packages2.py` names them: the upper 16 bits of a map's handle are the number of its archive, and the numbers follow the order of the `.rpf` files the game asks for (shift 83 here). `chains_live.py` lists the chains a running game knows. The plugin no longer waits for every file; a missing one is a hole and is counted in the log.

Seen in the game: hills, Chumash pier, beach and centre, 65 to 125 FPS.

### Ground in hard triangles on high hills

At 245 m the ground showed one texture per triangle, at 20 m it was right. That is the simple version seen from close by. The game measures the distance to a piece from its origin, height included, and the origins were all at 73 m, so the full version (270 m) never came up on a high hill. The north had `bases.txt` for this, the city had an empty one. `make_bases.py` makes it from the collision. Tiles whose base changes have to be built again: 166 in the hills. Not done yet.

### Traffic script out of memory

`Luau VM memory budget exceeded (16384 KiB)` with 158 roads. `max_memory_bytes = 33554432` under `[luau]` in `vise.ini` is the highest value VISE allows.

### Leonida's parked cars over the sea

Near the pier they stood in the air. The box of `SET_ALL_VEHICLE_GENERATORS_ACTIVE_IN_AREA` began at x -800, and the switches came on only 30 s after entering. Now the box covers the whole map and they are on from the first tick. After that no picture was taken in the direction of the sea.
