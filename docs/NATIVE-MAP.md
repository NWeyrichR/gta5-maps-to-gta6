# The map as GTA VI's own map files

Up to Sandy Shores a script created every piece of the map as an object. For the way north to Paleto Bay (322 full tiles, 13.8 GB unpacked) the map became **three of the game's own `.zmap` files**. The game streams them, swaps the levels of detail and drops what is far away. No script time, no swapping code, and Leonida is not beside it.

| File | Level | Holds | Seen up to |
|---|---|---|---|
| near | 0 | full tiles of 200 m; also loose small things and the surroundings | 270 m (small things 190 m) |
| far | 1 | the simple version of each tile | 1800 m |
| coarse | 2 | one light picture per 800 m block | 14 km |

`tools/gen_map.py` writes them (1498, 311 and 28 entities), `make_map.py` does the format.

## 1. The file must replace a stock one

VISE takes a `.zmap` only if a stock map has the same 64-bit name. We use a stock chain of three files that load on request and hold one prop each on the sea bed: `5a2a4dbd728be8dc`, `d3372bd3fc0eafd4`, `a697c6e4b050a4a9`. The parent keys inside them already link near to far to coarse. The stock prop stays as entity 0.

## 2. Page layout: three things that crash the game

| Mistake | What happens | Right |
|---|---|---|
| Data behind the type tables | freed after loading, then read | header, data, block list, type tables last; +0x4E = 4 KB pages to keep |
| A file above 64 KB whose size is no multiple of 64 KB | the game allocates the whole 64 KB steps and the rest apart; a list that runs across both is torn (write to an address ending in `0000`) | pad to whole 64 KB |
| A child with +0x7F = 255 | fault while loading | see below |

## 3. Parents and children

Checked in 2989 stock maps:

- +0x5C: place of the parent in the parent's file; +0x68: number of children; +0x64: distance at which they take over
- **+0x7F: 0 with a parent, 255 without**
- **flag 4** (0x180094 instead of 0x180090) on every piece of a chain
- +0x7E: 0, 1, 2 for the level, 5 for what stands alone

## 4. Making it load by distance

Asking for the maps by script (`REQUEST_IPL_HASH`, five ways of naming them) did nothing. Two marks keep a map out of the search by distance, and the plugin `vc2vi_map` clears both. Map store at image + 0xA024230 (build 1.0.2.1):

| Where | Meaning |
|---|---|
| +0x38 | records of 0x30 bytes: contents, +0x18 64-bit name, +0x24 flags (**0x100 = only on request**) |
| +0x9C | number of maps |
| +0xC8 + 0x18 | one u16 per map: **0x80 = left out of the search** |
| +0xC8 + 0x40 | boxes, 6 x i16 |
| +0xC8 + 0x50, 0x60, 0x70 | centres; + 0x80 reach squared |

The plugin also gives the stock maps inside the ported area an empty box, so nothing of Leonida shows up there. In the city they are left alone.

## 5. Scenery from a map file is not solid

The biggest surprise: everything was visible and the player fell through. The game's own ground comes from separate collision files, and scenery in a map file gets no physics even when its drawable carries a collision. An object made by a script does get it.

So close to the player every piece is there twice: the map file's is seen, and a hidden object with the same model carries. Both share one model in memory. Full tiles are made solid within 120 m, simple ones within 450 m, looking 5 seconds ahead along the way the player moves.

- An object is born loose and falls, and only becomes solid once it has been put in place: create it 200 m below, freeze it, then set its coordinates.
- Release the player only when the best version of the tile has been in place for 30 ticks. A piece pinned from far away does not carry at once.
- `GET_GROUND_Z_AND_NORMAL_FOR_3D_COORD` does **not** see such objects. Dropping the player is the only honest test: `run_ground_test.sh` compares where they stand with the height in the collision files.

## 6. Cameras and slow motion

- The camera that starts when the player stands still: `CAMERA::_FORCE_CINEMATIC_CAM_RENDERING "b,b->"` with `false, false` in every frame keeps it off. `_TRIGGER_CINEMATIC_CAM_EXIT` only changes to another shot. The script does this on foot only, so a car keeps its cinematic view.
- Seven time scales lie in a row at image + 0x6DD88F0 (f32, the smallest rules). A death uses the first (0.25, rising to 0.75) and the second, which is the one `SET_TIME_SCALE` writes; the way back to life sets the second to 0.2 for 8 s. The plugin holds both at 1 for 15 s: 0.252 was seen for one reading, then 1.
- Our script tells the plugin about a death through `SET_ENTITY_HEALTH` with an impossible value. The plugin leads that native through itself with a five-byte jump and compares the first instructions with this build before it writes anything.
- `LAW::_SET_CAN_LAW_ARREST_PED "h,b->"` with `false` is set on the map. It has not been tested with the police.

## 7. Open: the border that kills

Beyond Leonida's border the game kills the player after 61 seconds, for example at 4900 6600 or 4400 6600. What was ruled out:

| Idea | Result |
|---|---|
| Going back inside for one frame every 40 s | dead after 61 s |
| Keeping the time stamps that change at the border fresh (17 candidates found with `tools/memscan`) | dead after 61 to 64 s |
| Dropping deadly calls of `SET_ENTITY_HEALTH`, `_FORCE_PED_DEATH`, `APPLY_DAMAGE_TO_PED`, `EXPLODE_PED_HEAD` | none of them is called |
| Watching the damage routine at 0x2B831E0 | not called either |

One run with the time stamps seemed to survive. The player had just come back to life somewhere else, so check the position in such a test. Next idea: a hardware breakpoint on the health component.

## 8. The way north

GTA V's Alamo Sea lies at height 30 and its ocean at 0, but GTA VI has one sea level. The south of the map is 30 m lower than in GTA V, the coast at Paleto Bay is not, and between GTA V's y 5300 and 5950 the ground rises evenly.

## 9. Something to do

`vc2vi_challenges.luau` (F6): Chiliad Downhill, Paleto Express, Grapeseed Run, Alamo Sea Regatta and Blaine County Courier, with medals, money and best results. `gen_challenges.py` takes the routes from GTA V's road nodes. A base jump is switched off: `TASK_PARACHUTE "h->"` puts the player into free fall, but the canopy never opens.

## 10. Tests (23 December 2026, 1280x720, 8 GB card)

| Test | Result |
|---|---|
| Player put 4 m above 50 points of the whole map | nobody fell through; one came to stand 4 m below the highest surface |
| Frame rate in Paleto Bay and Sandy Shores | 53 to 60 (real frames, not generated ones) |
| Graphics memory | 6.7 to 6.9 GB; the game without the map 5.65 GB. Shorter distances (330 to 270 m) made no clear difference |
| Paleto Bay at night | street lamps, signs and masts lit |
| Traffic and walkers | also in Paleto Bay |
| Challenges | four started and photographed with vehicle, clock and target; none was driven to the end, Grapeseed Run was not started |
| Not tested | the drive from Sandy Shores to Paleto Bay, the pause map up north, a change to North Yankton, arrest |
