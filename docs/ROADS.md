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

GTA V has the same things in its own nodes: position, lanes each way, width of the middle strip, highway flag. So a conversion looks possible.
