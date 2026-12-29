# Trains

How GTA VI runs its trains, and how San Andreas' railway is given to that same system. No script moves a train: six kinds of data and one script call do.

## The parts

| part | where | what it holds |
|---|---|---|
| Rails | road regions `nodes<n>` and the overview graph | nodes of **class 11**, one way, link flag 64, width 1.5. A node every 3.4 to 20 m (median 8.4). Flag `0x1` = rail, `0x80000` = a train stops here |
| Trains | `platform:/data/ai/persistentcharacters` | a *persistent character* per service: driver, timetable, train configuration, how many trains, headway list |
| Timetable | `levels/americas/pedschedules.rpf`, a pack of *ped schedules* | legs from place to place: start, heading, end, radius, speed, whether to pause at the end |
| Index | `common:/data/ai/pedschedules.meta` (text) | timetable name -> pack |
| Rounds | `platform:/levels/americas/PublicTransportData` | per timetable: length, minutes for a round, box, and per leg its end, speeds and a rough line. Also the braking curve per train model (150 m to 0 before a stop) |
| Cars | `common:/data/ai/trainconfigs` (text) | which carriages, acceleration, braking |

The number of trains follows from the round: minutes of a round divided by the headway. VI's metro: 8.46 minutes, one every 2 minutes, 4 trains.

## What brings them to life

Nothing in the data starts a train by itself. VI's scripts call `_CREATE_PERSISTENT_CHARACTER (name)` and hand it over with `_ALLOW_PERSCHAR_AMBIENT_CONTROL`. Both need a script with a handler of its own; without one the call returns nothing. The entry in the file is the first train, the others hang on it (`+0x130`, count at `+0x138`).
`SET_RANDOM_TRAINS (false)` stops all of it.

A character whose entry names a headway list is not released by its timetable but by the timekeeper of trains, which needs the round in `PublicTransportData`.

## Traps

- `pedschedules.meta` is **text**. In an archive it must be a plain file (class `0xFF`). Stored as a resource (`0x0B`) it is opened without an error and stays empty: no timetable at all is known.
- A timetable names a passenger profile (`hash_05F04BF9`). If the game does not know it, the timetable is refused silently: the loader keeps a "failed" mark (`+0x28`, bit 0) and never tries again.
- Leaving `PublicTransportData` out of the level keeps every train with a headway waiting for ever.
- Named stations are optional: VI's freight legs have none that the player can use.
- One service with a headway but **no round** sets bit 2 of the timekeeper's flags (`0xA4B9C50 + 0x3A2`) and the timekeeper stops for good, for every line. After replacing `PublicTransportData` take the headway name from all services that lost their round.
- The headway list is by the hour. VI's lines keep two trains at night; copied as it is, six of eight trains "vanish" at 23:00 and come back at 6:00.

## Rails: a joint at every region border

A train's way is built from joint node to joint node (node flag `0x100`). VI has a joint at 530 of 572 places where the rails enter another road region. Without them a train is put at the border of a region that is not loaded, and disappears.

## Stations

Two more files lie in `road_nodes.rpf` beside the regions, `trainstationdata` (key `77ECDA9A`) and `traintrack` (`F698732C`). The game keeps both at `0xA4ACAA8`. If they are missing, nothing happens until a train stops at a station for the first time; then the game falls at `0x3127B50`.

- `trainstationdata`, 64 bytes a station: place, driving direction, name, doors left / doors right, length of the platform.
- `traintrack`: the closed track, its fork nodes and which node belongs to which station.

## Level crossings

The second word of a road node (`+0x10`) carries VI's marks: `4` on a **road** node = a train may come here, `0x400` on a **rail** node = a road crosses here. Counted in VI's 736 crossings (92 places): in every single one exactly one end of the road's link is marked, against 0.0 % of other road nodes; 85 % have a marked rail node. The marked road node lies 2.2 m from the rails (median). Without the marks drivers cross in front of the train.

## The driver

The train's driver is an ordinary persistent character with a driving task (step at `0x1781C30`). Each step ends with a wanted speed that is written into the train's record (`0xA4ACAF0 + 0x2C0 * n`, `+8`) and from there into the vehicle.

`0x1783000` decides why to slow down and stores the distance (`+0x550`) and the reason (`+0x554`) in the task:

| reason | meaning |
|---|---|
| 2 | the track ahead is taken (a guess from the code) |
| 3, 8 | a station, the end of the leg |
| 4 | a signal (a guess from the code) |
| 5 | the end of the known way |
| 6, 7 | a vehicle, a person in front |

Reasons 6 and 7 come from one separate function, `0x499C970`, the feeler. The driving options (`+0x140`, value `0x105883`, a constant in `0xE045E0`) have the known "stop for vehicles" and "stop for people" bits, but taking them away is **not** enough: the feeler still brakes with reason 7. San Andreas' trains brake for nobody, so the plugin gives the feeler the answer the game itself gives for a train that has none (nobody in the way). Stations are untouched by that: 22 m/s through a person on the rails, then a normal stop at the platform.

## Off the rails

A train hangs on its track by two physical joints. A hard enough hit breaks them (`0x3BFC5C0`, bit 2 of `+0xD8`), the driver gives up his task and the train stays where it is, for ever. `_SET_TRAIN_DESTRUCTION_ENABLED (train, false)` keeps it whole.

## A mass that nothing stops

After every physics step `0x38394F0` writes the body's measured speed into the train's movement record (`+0x1A4`), and the driver starts from that value again. A car wedged between train and ground kept it at 0, and the train stood for good. The plugin hooks that function: a train that has not left its rails and was faster than 3 m/s loses no more than 0.02 m/s in one step. This has been watched only as "does no harm": in the soak test below nothing got in the way, so the counter of hits stayed at 0.

## What was tested

- Through a person on the rails at 22 m/s, then a normal stop of 13 to 32 s at the platform; several times.
- Eight trains running at one in the morning.
- Before the crossings were marked, a car on the rails jammed a train. With the marks and the hook, five trains passed in a nine-minute watch without a stop outside a station.
- Not tested: riding in one, and a real hit with the hook in place.

## How it was found

`watch <address>` in the study plugin sets the processor's own write watch (Dr0/Dr7) in all threads and writes down who changes four bytes and from where it was called. The wanted speed led to the driver's task in two steps.
