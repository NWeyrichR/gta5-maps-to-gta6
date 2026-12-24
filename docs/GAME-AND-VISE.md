# How the game and VISE behave

Measured on GTA VI 1.0.2.1 with VODKA 0.4.13 and VISE 0.9.5.

## Rules for any new map

- **Objects made by script are born loose:** they fall and float on the sea. Pin them with `FREEZE_ENTITY_POSITION` the moment they exist.
- **Archetype box:** it is copied when the object is born. Swapping the model of a small stock object does not work well, because the game culls it by the old box. Use your own `.ztyp`.
- **Memory:** 27 large tiles at once crashed the game. Keep textures up to 512 px and only what is near.
- **Memory of a big map:** on an 8 GB card the game closed without a message at about 7 GB in use. See [SANDY-SHORES.md](SANDY-SHORES.md).
- **Files of a mounted map must not be rewritten** while the game runs, hard links included.
- **Creating many objects in a row** hangs `vise_core`. Wait between them.
- **A new `.ztyp` needs VISE 0.9.5.** On 0.7.1 it was registered and then failed to load (`failed to request the registered MapTypesStore resource`), even with a correct file.
- **Death zone:** too far out at sea, the game itself kills the player in about 60 s, even when invincible.

| Point | Result |
|---|---|
| 5600 4250, 5850 3850, 3400 8500 | death in about 60 s |
| 5400 4050, 2900 5750, 1500 4700 | 80 s without dying |

A test shorter than 80 s proves nothing. The exact border is not known.

- **Heat haze:** from 10:00 to 16:00 the game blurs everything past 200 m.
- **Leonida in the distance:** `SET_ALL_MAPDATA_CULLED` and `OVERRIDE_LODSCALE_THIS_FRAME` run, but do not hide the city.
- **Lights:** the outdoor lamps are in the game's own distant light files: see [LIGHTS.md](LIGHTS.md). `DRAW_LIGHT_WITH_RANGE` fills in those around the camera (252 lights that way: 35.3 FPS; 3 lights: 36.3, same scene).
- **Map groups:** `REQUEST_IPL_HASH` and its family take a **64-bit** name (mm3_64), not joaat. With the 32-bit one they do nothing and give no error.
- **Boxes of maps:** the game streams and culls a map by a box in its own table (`a0242f8`: centres at +0x50/+0x60/+0x70, offset and half size at +0x40, squared reach at +0x80). The box inside the file is not used for this.
- **Stock maps can be replaced** by VISE 0.9.5 (type, 64-bit name and version must match); new ones are skipped.
- **Cars** fall asleep past about 130 m, and the `DELETE` functions do not remove a car made by script.
- **Pedestrians** outside Leonida have no physics: they go in a straight line to the target, height included.
- **Pedestrians near the sea:** with ground less than about 3 m above sea level they count as swimming and sink to 0.9 m. Set their height on every tick.

## VISE Luau

- Do not use `vise.wait` inside `on_tick`: it hangs at `vise_core+0x16F36`. Count frames.
- A script may hold at most 256 KB of source, and too much work in one go stops it ("Luau execution budget exceeded"): spread it over ticks.
- There is no `os`. For time, use `MISC::GET_GAME_TIMER`.
- Globals are read-only: use `local`.
- Angles are in **radians**: `atan2(-dx, dy)`.
- "None" comes back as an empty handle, not `nil`: check with `DOES_ENTITY_EXIST`.
- `_CREATE_OBJECT`, `_CREATE_PED` and `_CREATE_VEHICLE` are queued and do not return the object: look for it with `GET_CLOSEST_*`.
- A new NPC can be born invisible: `SET_ENTITY_VISIBLE` and `SET_ENTITY_ALPHA`.
- Scripts reload by themselves when the file changes. **Do not do that to `vc2vi_probe.luau` with the game open:** it creates a second copy of the island.
- 64-bit numbers: build them from text, the validator refuses the literal.
- VISE menu: Insert. F10 belongs to VODKA. Own pages through `require("menu_bridge")`.

## Game functions in use

Call: `pcall(vise.native.call, "GROUP::NAME", "signature", ...)`. In the signature: `h` entity, `v3` position, `f32`, `i32`, `u32`, `u64`, `b` boolean, `buf` text or pointer; what follows `->` is the return value.

| Function | Signature |
|---|---|
| `CAMERA::CREATE_CAMERA_WITH_PARAMS` | `u32,v3,v3,f32,b,i32->i32` |
| `CAMERA::DESTROY_CAM` | `i32,b->` |
| `CAMERA::GET_GAMEPLAY_CAM_COORD` | `->v3` |
| `CAMERA::GET_GAMEPLAY_CAM_ROT` | `i32->v3` |
| `CAMERA::RENDER_SCRIPT_CAMS` | `b,b,i32,b,b,i32->` |
| `CAMERA::SET_CAM_ACTIVE` | `i32,b->` |
| `CLOCK::GET_CLOCK_HOURS` | `->i32` |
| `CLOCK::GET_CLOCK_MINUTES` | `->i32` |
| `CLOCK::PAUSE_CLOCK` | `b->` |
| `CLOCK::SET_CLOCK_TIME` | `i32,i32,i32,b->` or `i32,i32,i32->` |
| `ENTITY::DELETE_ENTITY` | `buf->` |
| `ENTITY::DOES_ENTITY_EXIST` | `h->b` |
| `ENTITY::FREEZE_ENTITY_POSITION` | `h,b->` |
| `ENTITY::GET_ENTITY_ALPHA` | `h->i32` |
| `ENTITY::GET_ENTITY_COORDS` | `h,b->v3` |
| `ENTITY::GET_ENTITY_FORWARD_VECTOR` | `h->v3` |
| `ENTITY::GET_ENTITY_HEADING` | `h->f32` |
| `ENTITY::GET_ENTITY_HEALTH` | `h->i32` |
| `ENTITY::GET_ENTITY_MODEL` | `h->u64` |
| `ENTITY::GET_ENTITY_VELOCITY` | `h,i32->v3` |
| `ENTITY::IS_ENTITY_VISIBLE` | `h->b` |
| `ENTITY::SET_ENTITY_ALPHA` | `h,i32,b->` |
| `ENTITY::SET_ENTITY_ANGULAR_VELOCITY` | `h,v3->` |
| `ENTITY::SET_ENTITY_AS_MISSION_ENTITY` | `h,b,b->` |
| `ENTITY::SET_ENTITY_COLLISION` | `h,b,b->` |
| `ENTITY::SET_ENTITY_COORDS_NO_OFFSET` | `h,v3,b,b,b,f32->` |
| `ENTITY::SET_ENTITY_HEADING` | `h,f32->` |
| `ENTITY::SET_ENTITY_INVINCIBLE` | `h,b->` |
| `ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG` | `h,b,b->` |
| `ENTITY::SET_ENTITY_ROTATION` | `h,v3,i32,b->` |
| `ENTITY::SET_ENTITY_VELOCITY` | `h,v3->` |
| `ENTITY::SET_ENTITY_VISIBLE` | `h,b->` |
| `GRAPHICS::DRAW_LIGHT_WITH_RANGE` | `v3,i32,i32,i32,f32,f32->` |
| `MISC::GET_GAME_TIMER` | `->i32` |
| `OBJECT::DELETE_OBJECT` | `buf->` |
| `OBJECT::GET_CLOSEST_OBJECT_OF_TYPE` | `v3,f32,u64,u64,b->h` |
| `PED::DELETE_PED` | `buf->` |
| `PED::GET_CLOSEST_PED` | `v3,f32,b,b,buf,b,b,b,b->b` |
| `PED::GET_PED_CAUSE_OF_DEATH` | `h->u64` |
| `PED::GET_VEHICLE_PED_IS_ENTERING` | `h->h` |
| `PED::GET_VEHICLE_PED_IS_USING` | `h,b->h` |
| `PED::IS_PED_DEAD_OR_DYING` | `h,b->b` |
| `PED::IS_PED_IN_ANY_VEHICLE` | `h,b,b,b->b` |
| `PED::IS_PED_IN_VEHICLE` | `h,h,b->b` |
| `PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS` | `h,b->` |
| `PED::SET_PED_INTO_VEHICLE` | `h,h,i32->` |
| `PHYSICS::ACTIVATE_PHYSICS` | `h->` |
| `PLAYER::PLAYER_PED_ID` | `->h` |
| `STREAMING::HAS_MODEL_LOADED` | `u64->b` |
| `STREAMING::IS_MODEL_VALID` | `u64->b` |
| `STREAMING::REQUEST_MODEL` | `u64->` |
| `STREAMING::SET_MODEL_AS_NO_LONGER_NEEDED` | `u64->` |
| `TASK::TASK_GO_STRAIGHT_TO_COORD` | `h,v3,u64,u64,u64,u64,u64,u64,u64,u64->` |
| `TASK::TASK_VEHICLE_DRIVE_STRAIGHT_TO_POINT` | `h,h,v3,f32,f32,i32,b->` |
| `VEHICLE::GET_CLOSEST_VEHICLE` | `v3,f32,u64,i32->h` |
| `VEHICLE::SET_DISABLE_SUPERDUMMY` | `h,b->` |
| `VEHICLE::SET_VEHICLE_ENGINE_ON` | `h,b,b,b->` |
| `VEHICLE::SET_VEHICLE_FORWARD_SPEED` | `h,f32,b->` |
| `VEHICLE::SET_VEHICLE_ON_GROUND_PROPERLY` | `h,b,i32,b->b` |
| `VEHICLE::SET_VEHICLE_STEER_BIAS` | `h,f32->` |
| `VEHICLE::_GET_VEHICLE_STEERING_ANGLE` | `h->f32` |
| `VISE::_CLEAR_OBJECTIVE` | `u32->b` |
| `VISE::_CREATE_OBJECT` | `u64,v3,b->i32` |
| `VISE::_CREATE_PED` | `u64,v3,f32->i32` |
| `VISE::_CREATE_VEHICLE` | `u64,v3,f32->i32` |
| `VISE::_SHOW_OBJECTIVE` | `buf,i32->u32` |


`TASK_GO_STRAIGHT_TO_COORD` really takes an 80-byte packet: target, then speed 1.0 and time -1 in one 64-bit value, and the rest zero.

The full list, with addresses, ships with VODKA in `profiles/natives.1.0.2.1.json`. When a signature was not known, it was read from the code with `tools/dis_at.py`.

## Crashes and what they mean

The trace is in `%APPDATA%\app.skuza.vodka\logs\launcher.log`; the number after `larp-image` is the RVA. The script log is `vise.log`, in the VODKA folder.

| Where | Cause found |
|---|---|
| `0x4DA6315` | pointer fixed twice (shared texture list), pointer to the end of the page (empty texture list, see FORMATS.md) or badly packed file |
| `0x19B5024` | RSC8 file compressed the wrong way |
| `0x325379` | shader without the `meta` mark at +4 |
| `0x4FF082F` | level of detail using a shader that does not exist |
| `0x528A1F7` | record +0xB0 with fewer geometries than the drawable |
| `vise_core+0x16F36` | `vise.wait` in `on_tick`, or objects created too fast |
| "no console layout" and `0xC0000409` | texture description VODKA does not recognise |
| closes while loading the save | four `.zmap` files of different versions installed together |

## Other useful addresses (1.0.2.1)

| RVA | What it is |
|---|---|
| `0x258E220` | registers a streaming file |
| `0x28C6A60` | reads the RSC8 header |
| `0x4EFCAA0` | page sizes |
| `0x1331660` | decompressor table |
| `0x3250DE` | texture size |
| `0x325270` | shader pointer fixup |
| `0x54BFF1` | uses the count of record +0xB0 |
| `0x74572B0`, `0x74572D0` | pause map layers and names |
| `0x76D5CD0`, `0x76D5C98` | model tables (from FasterMP) |
| `0xA92E780` | drawable dictionary table |

Executable date in the PE header: `0x6AF783D4`. The plugins check it before touching anything.

## Map files on a hard disk

VISE does not follow a junction inside `mods/stream` (it finds 0 assets), but `mods/stream` itself can be a junction to another disk. Measured with `tools/disk_bench.py`, two runs per disk, file cache dropped before each start, crossing the island at 70 m/s:

| | SATA SSD | Hard disk |
|---|---|---|
| Full tiles around the start complete after | 10.9-11.2 s | 13.0-13.7 s |
| Median load of a full tile while crossing | 282-287 ms | 341-397 ms |
| Time with a full tile missing within 250 m, after setting off from a teleport | 0-0.5 s | 2.5-3 s |

The simple version covered the ground in every run. Frame rate was not compared.
