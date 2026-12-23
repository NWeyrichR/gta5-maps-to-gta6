# Interior and traffic

## Bank

The interior is GTA V's own (`v_cashdepot`), with the same pieces, positions and scale. It is at `4505.5 4159.3`, floor at z 54.5, inside the tiles `vc2vi_ny_26_m26_int` and `vc2vi_ny_26_m27_int`.

`tools/prep_interior.py` picks what goes in: 299 pieces stay and 25 leave, because they belong to another stage of the mission, exist only for reflections, or are effects the VI shader cannot do (such as the mirror, which became a blue floor). The gate, the vault and the inner doors stay **open**, so you can walk everywhere.

The outer walls of the vault exist only in GTA V's reflection pieces (`plogint_vau_refem`, `plogint_vaultdoo_refonly`, `plogint_co1_refem`), so the walls of those go in. The face on the depot side (y 4167.4) is in no file we found: it is the corridor wall, mirrored. The back door is `des_plog_door_end`, the state after the explosion.

## Brad's grave

It uses the original open grave (`plg_03_grave_dug`), at x 2455 to 2465, y 4773 to 4780.

## Traffic

`tools/gen_npcs.py` takes the course of the road from GTA V's own traffic nodes (237 points) and writes `vc2vi_npcs.luau`.

- Up to 6 cars and 6 pedestrians at a time. Where they appear and leave is under "Measured" below.
- The game does not delete these cars (`DELETE_VEHICLE` and `DELETE_ENTITY` do nothing). So a stuck or distant car goes, with its driver, to a hidden depot (`DEPOT`) and comes back at another free spot on the road.
- Pedestrians walk on the flat shoulder (4.6 m from the centre; the deep snow starts at 4.7).
- The driver can turn invisible again after being created: visibility is checked on every stretch (`show`).
- Cars brake for any vehicle ahead, the player's included.
- Each car follows its lane, one lane per direction.
- A car only moves with a driver: the script checks who is in the seat (`PED::IS_PED_IN_VEHICLE`) and removes empty cars.
- NPCs made by script can be born invisible: `ENTITY::SET_ENTITY_VISIBLE` and `SET_ENTITY_ALPHA` right after creating them.
- Before creating a car, the script checks that the spot is free. A stuck or overturned car leaves by itself.
- `vc2vi_places.luau` shows the name on screen on arrival (North Yankton; the newer maps use [the game's own plate](NAME-PLATE.md)). The names written on the map come from the `vc2vi_map` plugin (see PAUSE-MAP.md).
- Limit: they do not enter side streets.

Main functions of the script, with the VISE signature:

| Function | Signature |
|---|---|
| `TASK::TASK_VEHICLE_DRIVE_STRAIGHT_TO_POINT` | `h,h,v3,f32,f32,i32,b->` |
| `VEHICLE::SET_VEHICLE_ENGINE_ON` | `h,b,b,b->` |
| `VEHICLE::SET_DISABLE_SUPERDUMMY` | `h,b->` |
| `ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG` | `h,b,b->` |
| `PHYSICS::ACTIVATE_PHYSICS` | `h->` |
| `VEHICLE::SET_VEHICLE_FORWARD_SPEED` | `h,f32,b->` |
| `TASK::TASK_GO_STRAIGHT_TO_COORD` | `h,v3` + 8 `u64` values |
| `PED::SET_PED_INTO_VEHICLE` | `h,h,i32->` |

Found in the executable, with the signature read from the code, but **neither used nor tested** in the final script: `TASK::_TASK_VEHICLE_DRIVE_TO_COORD_2` (`h,v3,f32,i32,i32,f32,f32->`), `TASK::_TASK_VEHICLE_GO_TO_POINT` (`h,h,v3,i32->`), `MAP::_SET_PAUSEMAP_COORDS_WITH_RADIUS` (`v3,f32,b->`). `MAP::_ADD_PROP_TO_MINIMAP` (`u64,f32,f32,i32,i32->`) was tried: it accepts our models but draws nothing.

## Measured on 22 December 2026

- **A pedestrian outside Leonida has no physics.** They go in a straight line to the task's target, height included. The target must be 1.0 m above the real ground (`GROUND`, made by `tools/gen_npcs.py`). Correcting the height from outside makes the person bounce.
- **Cars:** turning with `SET_ENTITY_HEADING` resets the tilt and jolts. Use `SET_ENTITY_ANGULAR_VELOCITY`.
- **From afar:** cars are born at 260-320 m and the script carries them along the road without physics up to 108 m, where physics takes over. People are born at 170-215 m. Out of the camera's view, both can be born closer.
- **Theft:** a car used by the player, or whose driver is out or dead, leaves the list at once. Before, it went to the depot (z 420, invisible) with the player inside.
- "No car" comes back from the game's functions as an empty handle, not `nil`: check with `DOES_ENTITY_EXIST`.

## How the cars drive (22 December 2026, second round)

- **Bends:** the route is smoothed (one point every 4 m) and each point has a top speed (`LIMIT`), braking before the bend. The car aims at a point of its lane just ahead and turns around its rear axle.
- **Wheels:** the game steers fully even in a gentle bend, which looks like a drift. The script reads `_GET_VEHICLE_STEERING_ANGLE` (1 = full) and corrects it with `SET_VEHICLE_STEER_BIAS`.
- **Collisions:** if the car loses speed or is pushed, the script lets go of it for 1 s. Before, it pushed whatever was in front.
- **Standing still:** it is frozen while the player is on foot; the handbrake does not hold it. With the player driving within 25 m it is released.
- **Obstacles:** behind an abandoned car, or the player's stopped car, it waits 2 s and goes round if the other lane is free.
- **Height:** kept per model in `ride`. A car reused from the depot keeps its own model; changing the name caused a jump of up to 31 cm when physics came on.
- **Theft:** the driver may resist; that is the game's own struggle (R key).
