# The roads of GTA VI: what the native traffic reads

Found on 23 December 2026 in the running game (version 1.0.2.1), from 15 loaded regions with 8,167 nodes and 16,933 links. Reading works; **writing our own regions is the next step and has not been tried yet.** `tools/dump_roads.py` saves every loaded region.

## Where

- Manager: pointer at `0xA9E88C0`. At +0xC30 it has 4,800 pointers, one per region; 0 = not loaded.
- The regions are 512 m squares, 60 across and 80 up. x index = floor(x / 512) + 30, y index = floor(y / 512) + 40, number = y index * 60 + x index.
- `PATH::_IS_ROAD_NODE_REGION_LOADED` asks whether the pointer is there.
- On disk the regions are in the package `levels/americas/road_nodes.rpf`; the pavements are in `pavement_nodes.rpf`.

## Region

Arrays are a pointer, a u16 count and a u16 capacity.

| Offset | Content |
|---|---|
| +0x00 | nodes, 0x34 bytes each |
| +0x10 | links, 0x20 bytes each |
| +0x20, +0x30 | not in every region, unknown |
| +0x40 | pieces of 44 bytes: two points, a direction, a node id, the flags of the node (0x08 seen on water) |
| +0x50 | not in every region, unknown |
| +0x70 on | per array: hash, size in bytes, pointer |

## Node

| Offset | Content |
|---|---|
| +0x00 | x, y, z |
| +0x0C | flags. 0x0100 = junction or end of a road |
| +0x10 | more flags, mostly 0 |
| +0x14 | its own id: u16 region, u16 number in the region |
| +0x18, +0x1C | the junctions the road leads to; a junction names itself in the first |
| +0x24 | speed limit in m/s, half float |
| +0x26 | first link |
| +0x28 | metres to the junction |
| +0x2C | number of links |

## Link

| Offset | Content |
|---|---|
| +0x00, +0x04 | ids of the two nodes |
| +0x08 | width in metres |
| +0x14 | flags. In a boat region 0x4000 marks the second of the pair |
| +0x18 | two bytes, unknown |
| +0x1A, +0x1B | **lanes there, lanes back** |
| +0x1C | length in metres, u16 (right for 16,716 of 16,726 links) |

More of a node: `+0x2A` 1, `+0x2B` **class**, `+0x2D` density, `+0x2E` 0x200. Nodes of a region are sorted by y; the game searches them by halves.
More of a link: `+0x0C` width of the middle strip, `+0x1E` code of the road.

## GTA V's roads as GTA VI's network

`make_roads.py` turns GTA V's own nodes (`paths.xml` through CodeWalker) of the ported area into regions of this format: 53 regions, 8750 nodes, 18018 links -> `vc2vi_roads.bin`. The plugin `vc2vi_map` puts them into the game.

### Classes

`GET_CLOSEST_VEHICLE_NODE` and everything built on it accept **classes 0 to 4 only** (mask `0x1F` at image+`0xA15E2C0`), within 50 m. With other classes the roads are there but the game says "not on a road". Used: highway 1, normal street 3, dirt road 8, off-road track 7. So dirt roads and tracks are open to GPS and special searches but get no ordinary traffic. Water nodes (flag bit 3) are skipped by the search.

### Putting a region in place

The manager is at `[image+0xA9E88C0]`; the grid is 60 columns x 80 rows of 512 m, one pointer each at `+0xC30`. For a region it has just loaded the game does three things, and so do we, in its own thread:

1. writes the pointer into the grid,
2. calls `0x552CFD0 (manager, nodes, count)`,
3. calls `0x17024F0 (manager, number)`, after all regions are in, because roads lead from one into the next.

### Regions the game already has

14 of the 53 lie where Leonida's sea has (nearly empty) road files, and the game kept taking ours away again there. At the start it makes a list of the regions that have a file: count at `+0x13004C`, entries of 0x14 bytes at `+0x130050` with the region's number at `+4`, and the number of the file per region at `+0x12B548` (`0x3FFFFF` = none). Our numbers are taken out of that list and marked "no file", which is exactly how a region without a file looks. After that the game never touches them.

## Traffic by the game itself

Since 23 December 2026 the script no longer steers. With GTA V's road nodes in the network **and** GTA V's collision in the list ([Static collision](STATIC-COLLISION.md)) the game does everything alone: turns at corners, waits at junctions, goes round obstacles, up to at least 250 m away.

- Drivers: `TASK::TASK_VEHICLE_DRIVE_WANDER "h,h,f32,i32,i32->"` (driver, car, m/s, style 786603, 0). `TASK::SET_DRIVE_TASK_CRUISE_SPEED "h,f32->"` when the road changes.
- People on foot: see [Footways](#footways). `TASK::TASK_WANDER_STANDARD "h,f32,i32->"` does not work on this map: in Paleto Bay none of 92 samples moved.
- `PED::SET_BLOCKING_OF_NON_TEMPORARY_EVENTS "h,b->"` must be **false**. With true, which the old script needed, nobody reacts to shots. With false they run away, drive off or shout, as in Leonida. `PED::IS_PED_FLEEING "h->b"` and `PED::IS_PED_RESPONDING_TO_THREAT "h->b"` tell when.
- `VEHICLE::SET_DISABLE_SUPERDUMMY` and `ENTITY::SET_ENTITY_LOAD_COLLISION_FLAG` are no longer needed.

The script `vc2vi_npcs.luau` only decides how many there are, where they appear and disappear, and how fast a road is. It went from 962 to 690 lines.

## Footways

Status, 24 December 2026: measured in the game. In Sandy Shores people were moving in 70 of 76 samples, on the line of the footway. In Paleto Bay they walk too (1 to 2 m/s); before, none of 92 samples moved. No picture with a walker in it yet.

**Problem.** People stood still in the road. Two causes: they were placed 3.4 m beside the middle of the lane, which is about 0.6 m beside the lane; and `TASK_WANDER_STANDARD` left them standing. We think it needs GTA VI's navigation mesh, which this map does not have. Around Sandy Shores most of them did move (98 of 141 samples), and we do not know why there and not in Paleto Bay.

**GTA V knows where people walk.** Its navigation mesh (`.ynv`) has flags per polygon. `cwx paths <game> <out.txt> x0 y0 x1 y1` writes them: 2,147,800 polygons for this area.

| Flag | Meaning |
|---|---|
| first number, 4 | pavement (1,363 polygons here, nearly all in Paleto Bay and one place at 4000 2500) |
| first number, 64 / 128 | steep / water |
| second number, 64 / 1024 / 4096 | inside a building / road / rails |

`gen_npcs.py` (`footway`) looks sideways from every 4 m of road, up to 13 m, and takes the first pavement; without one, open ground at least 1.5 m from any road polygon. Places with no mesh (walls, fences) are not used, a footway is at least 32 m long, and one that jumps more than 3 m sideways ends there. Check: of 7,005 points, 0 lie on a road polygon.

The person then gets `TASK::TASK_GO_STRAIGHT_TO_COORD` to a point 12 m further along, again when 5 m are left, and turns round where the footway ends. This is the script leading them, not the game's own pavement network (`pavement_nodes.rpf`), which is still to be studied.

## Braking before a bend or junction

Status, 24 December 2026: measured in the game. 200 samples in junctions: 7.1 m/s on average, 9.3 at most. The same streets are driven at up to 13 m/s.

The speed for every point of a road was already worked out with braking distance, but the script asked for the *higher* value of the two directions. Before a bend that is the value of the cars coming out of it, so nobody braked. Now the car's direction is taken from its last two places, the lowest limit within the next 2 s of driving counts, and a car is asked every 30 ticks instead of 90. Junctions off the highway (nodes with more than two neighbours, flag 32) have a limit of 7.5 m/s.
