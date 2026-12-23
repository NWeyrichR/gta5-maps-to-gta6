# Police stations with people in front

`vc2vi_police.luau`: two patrol cars and five officers at each station (Sandy Shores and Paleto Bay). They lean, smoke, use the phone, drink or stand and talk. Everything is GTA VI's own: cars, paint, people and scenes. They are made one at a time within 170 m; the officers are taken away beyond 260 m. How the police force itself was brought to the map: [LAW.md](LAW.md).

![Sandy Shores](photos/police-sandy.jpg)

## Cars

A patrol car is an ordinary model with a preset, given by `VEHICLE::_APPLY_VEHICLE_PRESET_BY_HASH "h,u32->"`. Right after creation the preset can get lost (the car stays a plain gold or white one), so it is given again until the car has settled.

| Model | Presets | Look |
|---|---|---|
| `0xBF0A70C52349C98F` (stanierg2) | `0x8BDE041C`, `0x7F8AE636` | sheriff |
| same | `0x2CA274DE`, `0xD75192A7` | city police |
| `0xE72C86983FEF4C16` (lowline) | `0xFEB8CA15` | sheriff, Mariana County |
| `0x006FB8715D528CAE` (buffalo6) | `0x845C4327` | Vice City police |

The game never deletes a car made by a script, whatever is asked. So parked cars stay where they are, frozen, and are used again the next time.

A car made while the player is far away hangs in the air or falls through ground that has not been loaded. It stays frozen until `HAS_COLLISION_LOADED_AROUND_ENTITY` says yes; then it is set to its place, and `PHYSICS::ACTIVATE_PHYSICS` and `SET_VEHICLE_ON_GROUND_PROPERLY` put it down.

## Officers and scenes

Models `s_m_x_lc_policeambient_00` and `s_f_x_lc_policeambient_00` wear the sheriff's uniform; `lc` can be one of ab bv ca ha kc lc lx mc pg vb wb.

`TASK::TASK_START_SCENARIO_IN_PLACE_HASH "h,u32,i32,b,u32,f32,b->"` takes the joaat of the scene's name: `stand_smoke`, `stand_cellphone`, `stand_armscrossed`, `stand_drink`, `stand_generic`, `stand_police_guard`, `lean_wall_back`, `lean_backonsidepanel`, `lean_backonhood`, `sit_bench`... Do not use `TASK_START_SCENARIO_IN_PLACE`: it stops the game.
