# GTA San Andreas' map in GTA VI

Work in progress. The tools are in [`maps/san-andreas`](../maps/san-andreas); they read an installed PC version and hold nothing of the game. How the pack gets into the game: [DLC-PACKS.md](DLC-PACKS.md).

More pages: [people](PEOPLE.md), [rooms behind doors](INTERIORS.md), [six stars](STARS.md), [gangs](GANGS.md), [trains](TRAINS.md), [wires](WIRES.md), [water](WATER.md), [moving things](ANIMATED.md).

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

`whole.py models`, `roadnet.py`, `wires.py lines|build|map`, `whole.py world`, `whole.py pack`. Every step goes on where it stopped.

## Dark pieces in the sunlight: an empty relief slot (2026-12-28)

Parts of roads and walls were black in full sun, with hard edges where two pieces meet.

- **How to tell it from a shadow:** keep the camera still and change only the hour. A shadow moves. Here one half of a flat road was lit at 8 h and only the other half at 12 h, and the edge stayed on the seam.
- **Cause:** San Andreas has no relief maps, so the slot `BumpTex` (0x1E77BF4C) of the standard material was left empty. On Suspect Native 3.0.1 that behaves as if the surface were strongly tilted along the texture's direction. The two halves of a road have mirrored textures, so they tilt opposite ways.
- **Fix:** v2vi's `Maker(..., fill=True)` puts its flat map (`cayo_neutral_n`) into the empty slot. `whole.py` does this now.
- **Check:** export a finished model (`openrage-cli rpf scan-export <model> 0 out.gltf`) and look at the texture list of its materials: slot 5 must be there. The normals in the file were right all along.

## Pale or dark trees far away: the colour behind the holes (2026-12-28)

Leaf pictures have a colour where they are transparent too. San Andreas often has beige there (`veg_largefurs06`: 163,156,142 behind leaves of 84,96,82) or black (`planta256`). Nobody sees it close by. The smaller copies of a picture, used far away, mix it into the leaves: firs on the hills looked frosted, palms too dark.

`mesh.bleed` gives the hidden part the colour of the nearest drawn part before the smaller copies are made. The holes themselves are unchanged.

## The pause map in 3D

![Los Santos on the pause map](photos/sa-pause-map.jpg)

`maps/san-andreas/pausemap.py` makes the tiles, `names.py` the words and icons, `plugin-dlc/src/names.rs` puts them into the game.

- **Which surfaces are streets?** `roadtex.py` asks the game itself: a texture that lies under San Andreas' own car paths is a street (28,991 nodes, 240 textures, 123 of them streets). So flyovers keep their height and the street below stays visible.
- **Buildings** are the shapes of the collision. San Andreas' collision faces are wound the other way round: turn them, or 77% look down.
- **What is land and what is a building?** Not the material. A model is land when nearly all that looks up in it is the lowest thing there *and* it has little wall for its floor. A roof with no floor below it is caught by the lowest point within 24 m.
- **Do not draw the ground from the collision's triangles.** One colour and one direction for each triangle looks low poly. The ground is a grid of 8 m with smooth directions and a vote for each colour at each point; triangles are cut along the line where one colour overtakes another. The sea is one of the colours, so the coast is smooth too. Flat areas of one colour become large pieces.
- **The file is asked for too early.** The grid of the map looks its files up once, by name (0x168BD30), before a pack of ours is open, so all cells stay empty. `tiles()` asks again for each empty cell in the game's own way: 0x4F66800 (2, name) gives the key, the second function of the cell takes it.
- **Any colour, not only the palette.** Each point has a second colour, always white in the game's own tiles. It multiplies the first one: palette code `3c05003c` (plain white) with it gives exactly that colour, a ground code with it keeps the shading. The desert is the game's sand (`1e05001e`) times 255,212,172 (255,176,118 at first, which was too strong). `swatch.py` makes a chart of both in the sea.
- **Limits.** The game's own tiles have up to 222 parts; ours have up to 500 and are drawn without fault.
- **Icons without a script.** `BLIP_ADD_FOR_COORDS` enters the icon as the calling script's own (0xD3B910) and crashes when there is no script. 0x29E9930 (result, style, place) makes the icon only; its number is at +0x10. `SET_BLIP_SPRITE` and `_BLIP_SET_TEXT_BY_HASH` work on it, `DOES_BLIP_EXIST` needs a script.

## The border kills one step earlier than we thought

Dropping the border's entry in 0x4BC3070 (NATIVE-MAP.md, section 7) is not enough on this build of the project: the player still died. 0x10DAD80 **starts** the effect and takes the health in the same step, before 0x4BC3070 is asked. The kind is at +0x194 of its first argument, `0x5595784F` for the border. For beings that are not to be touched the function itself leaves with 0, and the plugin does the same for this one kind. The player then stood in Las Venturas for 205 s; taking all health the normal way still kills.

## Do not wake a dead player yourself

`RESURRECT_PED` and `NETWORK_RESURRECT_LOCAL_PLAYER` wait for the ped's movement and for the physics. Called from our hook in the scripts' turn the game stands still for ever, at once or at the second death. It is not needed: the game gets the player up by itself at the same place after about 7.7 s. The plugin only takes the look of death away (red picture, slow time).

## An interior alone in the sea

`airport.py` puts the airport's halls at a place outside the map's drawing distance. The walls have one side only, so the sun shone in; two closed shells around the halls stop it.

## How much traffic, and where not

- **Amount:** San Andreas gives each node of a street one of four levels of traffic, and each kind of district a number of cars (`popcycle.dat`). `roadnet.py` multiplies both into VI's density: Grove Street went from 9 to 2, the Strip stays at 11.
- **Strips and lawns:** some of San Andreas' own car paths lead straight over the green or paved strip between two carriageways. `lawns.py` finds them by the texture that is seen (the collision calls many lawns tarmac). `roadnet.py` takes them out where both ends still reach each other, and all ways on the golf courses. Long tracks through meadows stay.
- After a change of the links the measured widths (`widths.pickle`) must be made again; `roads.sh` does it.
