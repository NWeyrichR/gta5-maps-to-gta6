# GTA San Andreas' map in GTA VI

Work in progress. The tools are in [`maps/san-andreas`](../maps/san-andreas); they read an installed PC version and hold nothing of the game. How the pack gets into the game: [DLC-PACKS.md](DLC-PACKS.md).

## Size

| | |
|---|---|
| objects outside | 45,055: 38,905 near ones, 6,150 far copies |
| models | 11,139 with 1,602 texture files |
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

## Order of the build

`whole.py models`, `vi_roads.py`, `whole.py world`, `whole.py pack`. Every step goes on where it stopped.
