# Animals and people with something to do

## GTA V's scenario points

GTA V says where people sit, smoke, lean, fish or work, and where animals live, with *scenario points*. `cwx scn` writes the game's `.ymt` files as XML and `make_scenarios.py` turns those inside the ported area into `out/scenarios.txt`: type, place, heading, hours, chance and model set. There are 13,064.

## Animals

`make_animals.py` picks the animal points and thins them out (1,111 places), and `vc2vi_animals.luau` puts **GTA VI's own animals** there: rabbits, coyotes, panthers, cattle, deer, gulls, rats, pigs, cats, hens, dogs, boars, crows and hawks.

- at most 12 at a time, made between 45 and 150 m from the player and taken away beyond 210 m
- they keep the behaviour the game gives them (`FLOCK::_ALLOW_ANIMAL_WILD_BEHAVIOUR`, `TASK::TASK_WANDER_IN_AREA`): graze, flee, attack
- seen in game: rottweiler, coyote, gulls, German shepherd. `crm_cat_feral_m_00` did not load once; the script then gives that place up

Useful calls: `VISE::_CREATE_PED "u64,v3,f32->i32"`, and `HAS_MODEL_LOADED` before it.

## People

GTA VI's names for scenes a single person can play: `stand_smoke`, `stand_cellphone`, `stand_generic`, `stand_armscrossed`, `sit_ground`, `sit_bench`, `lean_wall_back`, `lean_backonhood`.

- `TASK::TASK_START_SCENARIO_IN_PLACE_HASH "h,u32,i32,b,u32,f32,b->"` makes a person play one. The police stations use it.
- `TASK::CREATE_SCENARIO_POINT_HASH "h,u32,v3,f32,u64,f32,b->h"` makes a real point. The points exist afterwards, but no passer-by was seen using one by itself.

Not done yet: people from GTA V's points in the streets, crews at the fire stations and hospitals.
