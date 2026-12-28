# GTA San Andreas' map in GTA VI

Work in progress. The tools are in [`maps/san-andreas`](../maps/san-andreas); they read an installed PC version and hold nothing of the game. How the pack gets into the game: [DLC-PACKS.md](DLC-PACKS.md).

## Size

| | |
|---|---|
| objects outside | 45,055: 38,905 near ones, 6,150 far copies |
| models | 11,264 with 1,615 texture files |
| most objects loaded in one place, squares of 256 m | about 11,000 near ones and all far copies; VI has room for 22,500 single objects |
| car nodes | 30,587, of them 1,596 for boats |

So all of it fits without lists. The map is moved by (1800, 5600, 0.3). The 0.3 brings San Andreas' sea level, 0, to VI's.

## What was learned

- **Turns** of placed objects go into a VI map as they stand in the IPL. For moving points yourself use (-x, -y, -z, w).
- **No normals:** map models have none, so they are computed, smooth over edges below 40 degrees.
- **One texture dictionary for each TXD.** The IDE's `txdp` lines become the texture chain, so the game loads what is near.
- **Flat models** need a thickness: VI's box may not be flat. A triangle of 2 cm at a corner does it.
- **Collision** goes into files of its own, in world coordinates, one for each 256 m square. Placed models are not solid by themselves.
- **Lanes:** a link's navigation node has two lane counts. Bits 8-10 are the lanes **toward** the node it is attached to, bits 11-13 the other way. Checked on one-way roads: the opposite carriageway lies on the left in 6,290 of 7,155 cases, as it must with right-hand traffic.
- **Roads** become VI's own road regions with spawn links: 28,036 nodes in 145 regions, no fault by v2vi's checks. Rings without a junction are left out, VI needs one at the end of each road. Not yet seen in the game.

## Lights

San Andreas keeps lamps in the models ("2dfx" entries of type 0): 20,890 of them stand outside, on 128 models. VI hangs lights on the placed object, as v2vi's `lights.py` found out. We do the same.

- Position, colour, range and corona come from San Andreas; strength and flags from VI's own street lamps and beacons (`types-am_streetlights`). A lamp with range 0 is only a corona there, and becomes a small light of 4 m, like VI's red beacons.
- Lamps marked for the night burn from 20 to 6, hours word `0xF0003F` (one bit for each hour).
- Lamps higher than 1.5 m get a plane that keeps the light from going up.
- Of a traffic light only the red lamp is made for now, since nothing switches the colours yet. Level crossings are left dark. That leaves 14,355 lights.
- **Lit windows and neon** are 130 objects that San Andreas shows only at night. VI has a definition with hours, class `0x76B0C56C`: the plain one (0xB8 bytes) and 8 bytes more, the hours word first. The openRAGE converter does not write it, so `with_hours()` turns a finished types file into one.

## Order of the build

`whole.py models`, `vi_roads.py`, `whole.py world`, `whole.py pack`. Every step goes on where it stopped.
