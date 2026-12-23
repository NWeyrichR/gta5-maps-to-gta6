# Sandy Shores and the Alamo Sea

The second map. It uses the formats and the method of North Yankton (see [How it works](HOW-IT-WORKS.md)); this page only holds what was new.
Its tools are in `maps/sandy-shores`; every tool there that shares its name with one in `tools` is the same tool, adapted.

Since then the map reaches Paleto Bay and is loaded by the game itself: see [The map as GTA VI's own map files](NATIVE-MAP.md).

## Where it is

GTA VI position = GTA V position + (2400, 150, -30). The playable part is x 2000 to 5000, y 3350 to 5350 (150 tiles of 200 m); the scenery round it is simple.

| Place | Coordinates |
|---|---|
| Sandy Shores | 4250 3850 8 |
| Trevor's trailer | 4375 3968 3 |
| Alamo Sea | 3250 4150 0 |
| Grapeseed | 4100 4980 12 |

It lies on the same piece of sea as North Yankton, so only one of the two can be loaded. `use_map.ps1 sandy` or `use_map.ps1 yankton` chooses it, with the game closed.

## The lake was GTA VI's own sea at first

Replaced: the lake is now water of its own, see [Water](WATER.md). This is how the first version worked.

GTA V keeps the Alamo Sea at height 30, so the map was moved down by exactly 30 m: the lake bed and the shore are ours, and the water between them is GTA VI's ocean at height 0.
Swimming, reflections, transparency and caustics come from the game. Nothing had to be converted: GTA V's water quads and river shaders are skipped.

The ocean has waves, though. A swimmer in the lake went from -1.25 to +0.90 m. With `WATER::_OVERRIDE_OCEAN_BEAUFORT_SCALE(0, true)` it is 2 cm. The script sets this within the map only and gives the wind back (`-1, false`) outside it.

## What a town needs that an island in the snow did not

- **Hundreds of materials per tile.** A tile of the town had up to 1474. `atlas.py` puts the small textures of props and signs (up to 256 pixels, materials with less than 150 m² in the tile) on 1024 x 1024 sheets. It moves whole compressed 4x4 blocks, so nothing is recompressed, and it cuts triangles where the texture repeats. 1474 became 252.
- **Plants are 40% of all vertices.** The exporter takes GTA V's own medium model for them, and the low one where that is still heavy.
- **Text files too big to cut.** The exporter writes one file per tile itself (`CWX_TILES`) instead of one mesh file that is split afterwards.
- **Litter in the collision.** Three tiles had more than 520000 solid triangles, over the limit of 16 children with 65535 each. Triangles under 0.002 to 0.06 m² are left out, smallest first, until 220000 are left; terrain always stays.
- **Broken numbers.** GTA V has a few models with NaN or gigantic texture coordinates. Cutting those at every repeat took 6 GB of memory for one tile; coordinates that span more than 60 repeats are now wrapped.

## Traffic on many roads

`gen_npcs.py` reads GTA V's road nodes and makes long roads out of them: at each junction a road goes on along the straightest link, and what is left becomes further roads.
Boat nodes on the lake are at height 30 exactly and are skipped. The script keeps each car on its own road; where two roads cross, the one further down the list waits.
VISE refuses scripts over 256 KB (`max_source_bytes`), so the roads are stored as differences between points.

## People near sea level

Within about 3 m of sea level the game takes a walker for a swimmer: `IS_PED_SWIMMING` is true with the hips 2.6 m above the water, and the person is pulled down through the ground to height 0.9. The town lies at 2 to 3 m, so everybody there was under the street.
`tests/walk_test.luau` tried seven ideas side by side. Gravity off (person or entity), collision off, an upward speed and waiting for collision changed nothing. Setting the height on every tick works, and the walk goes on normally: height 1.0 m above the ground for 15 s. The traffic script does this wherever the ground is below 6 m.

## Pause map

Roads are drawn from the same nodes, as flat ribbons laid on the ground, which is cleaner than using the road models. Ground below sea level is left out, so the lake appears by itself.

## The far scenery must be light in three ways

The first version was 1.5 million triangles for one 800 m block and brought the frame rate down to 33. What was wrong, in order of weight:

| Cause | Change | Result |
|---|---|---|
| Terrain with four blended layers is cut fine so that the layers can overlap | far away each triangle gets only its strongest layer | 1453719 to 179229 triangles in one block |
| One material is one draw call, and there were 10403 of them | every small texture goes on shared sheets | 963 materials; 4462 to 1649 draw calls per frame |
| Textures of 256 pixels for things a kilometre away | 64 to 128 pixels | 1.15 GB to about 0.6 GB unpacked |

`DISTANT=1` switches all of this on in `ny_build.py` and `atlas.py`. Measured from 60 m above the lake: 33 FPS before, 57 after.

### One baked picture for the ground

One layer per triangle left hard-edged triangles all over Mount Chiliad. `bake.py` (`BAKE=1`, `maps/sandy-shores/build_bake.sh`) now mixes GTA V's four layers and their mask into one picture per far piece, seen from above:

- 1024 pixels for 200 m in the hills (0.2 m a texel), 512 on flat land, 1024 for the 800 m blocks.
- Each layer is read at the size that matches the picture, so nothing flickers. Pixels no triangle covers are filled from the next smaller level.
- All ground materials of a piece become one. 392 pieces: 476 MB before, 398 MB after, about seven minutes to build.
- The dithered steps used close by do not work far away: once their mips are small, a step is either all there or gone, for the whole triangle.

The soft gleam of the hills at a low sun is not the shine texture: an all-black one looks the same as none, and white, green and blue only add gleam.

## Sand on the asphalt

GTA V lays sand, dirt and cracks over its town roads as see-through pictures. The material used here has no soft transparency, so they were drawn dithered: grainy sand all over the road, and cracks that looked like rows of teeth. `patch_sand.py` takes the sand and dirt out of the draw passes of finished tiles, and keeps only the parts of the cracks that are at full strength. 136 materials in 42 files. Painted lines and road edges stay. `what_is_at.py x y` tells which pictures lie at a place.

![Road in Sandy Shores](photos/sandy-asphalt.jpg)

## Memory

An 8 GB card is the limit. `mem_size.py` prints what the pieces take once unpacked. All full tiles together are 8.4 GB, and the game closed twice without a message: with full tiles kept up to 800 m away, and again with 540 m (last reading: 7.1 GB of graphics memory).
Full tiles now load within 330 m and leave at 460 m, and the far scenery is lighter; the simple version of every tile stays. Graphics memory was between 5.9 and 6.6 GB since then, with no crash.

`tests/loaded_test.luau` asks the game which tiles it still holds: a tile that left is really given back.

## Never write to the map's files while the game runs

The stream folder holds hard links to the build output, so rebuilding a file changes the one the game has open. After the menu map was rebuilt that way, the game stopped answering every request for models: no error, no disk activity, tiles stuck at "load 4". The same tour after a restart, with nothing being rebuilt, had no stuck tile. The cause was not proven beyond that comparison.

## Script time

VISE stops a script that works too long in one go ("Luau execution budget exceeded"). Preparing 25 roads did that. The traffic script now prepares half a road per tick.

## Small finds

- `gz_v_ducttape` is a 4x4 texture in pure magenta that GTA V recolours. `fix_magenta.py` repaints such placeholders.
- The interiors have painted shadows and see-through dirt (`*_shadowmap`, `v_mp_dirt`). Cut out instead of blended they become black blots, so they are left out; GTA VI makes its own shadows.
- Five textures in GTA V's files say 512 pixels but hold 256, and a few hold nothing. The size in the texture list has to match the data.
- GTA VI puts its own people on jet skis on the lake.

## Tests (23 December 2026, 1280x720, 8 GB card, map on a hard disk)

| Test | Result |
|---|---|
| Player dropped at 30 points over the whole map | all on solid ground or in the lake (5 kept sliding down steep slopes); nobody fell through |
| Car over the longest road, 3.8 km at 45 m/s (160 km/h) | ground always there, tiles kept up |
| Boat, 418 m over the lake | floats and drives, height steady |
| Trevor's trailer, 24/7, Ammu-Nation | open, furnished, lit |
| Night | street lamps, signs and masts lit, near and far |
| Pause map | lake, roads, houses and names at three zoom levels |
| Traffic | cars and walkers on many roads, walkers on the ground |
| Changing to North Yankton and back | both load |
| Frame rate | 45 to 97 FPS in the pictures |

Loading from the hard disk takes about 4 to 5 minutes from starting the game to standing in the town; after a jump across the map the full detail arrives in 5 to 10 seconds.

![Sandy Shores](photos/sandy-town.jpg)
![Alamo Sea by boat](photos/sandy-boat.jpg)
![Night](photos/sandy-night.jpg)
![Pause map](photos/sandy-map.jpg)

## Known issues

- Doors of the shops are left out, since nothing here can swing.
- From high up Leonida's towers can still be seen on the horizon.
