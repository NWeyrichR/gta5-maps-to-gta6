# GTA V maps in GTA VI

Tools, scripts and notes for exporting maps from **GTA V** to **GTA VI** on PC: models, textures, collision, lights, traffic, place names and the 3D pause map.
It runs through **VODKA 0.4.13 / VISE 0.9.5**, on game build **1.0.2.1**.

> This repository holds **only the tools, scripts, plugin and documentation**.
> The converted models, textures and collision come from Rockstar's files and are **not** on GitHub. Anyone who owns both games can generate them with the scripts here.

## Maps

| Map | State |
|---|---|
| North Yankton | works, as an island at sea; details below |
| [Sandy Shores and the Alamo Sea](docs/SANDY-SHORES.md) | works: town, lake, Grapeseed, Mount Chiliad and Paleto Bay as [the game's own map files](docs/NATIVE-MAP.md), lights, traffic, pause map, challenges |
| [San Andreas (GTA SA)](docs/SAN-ANDREAS.md) | in progress since 2026-12-27, replaces the V maps: loads as [a real DLC pack, without VISE](docs/DLC-PACKS.md); the whole map, its collision and lamps load |
| [Los Santos](docs/WHOLE-MAP.md) | in progress: the city itself is in (beach, west, centre, airport, port, Hollywood, industrial area, San Pedro); hills, the rest of the country and joining it with the north are still to come |

The guides in `docs` use North Yankton as the worked example.

## North Yankton: what is in it

| Part | State |
|---|---|
| Whole island, near and far, with collision | works |
| Interior of the prologue's depot/bank, same pieces and positions as GTA V | works |
| Brad's grave | works |
| Island on the 3D pause map, with terrain, roads and buildings | works (simple version) |
| Cars and pedestrians on the main road | works (test version) |
| 252 original lamps, lit at dusk and visible from afar | works |
| Hills hiding Leonida on the horizon | works from the ground; from high up the city still shows |

## North Yankton: where it is

Centre of the island: `4500 4250 73`. The playable part runs from x 1400 to 5400 and from y 3750 to 5750.

| Place | Coordinates |
|---|---|
| Road in front of the bank | 4501 4249 52 |
| Bank gate | 4521 4161 55 |
| Vault | 4498 4161 55 |
| Brad's grave | 2460 4776 90 |
| Main road | from 2041 4544 to 4923 4210 (2951 m) |

**Careful:** too far out at sea (for example `5600 4250` or `3400 8500`) the game itself kills the player after about 60 s.

## Keys

- **F5**: holds the time of day (8:00, 18:00, 22:00); once more lets the clock run, which is the default
- **F12**: turns cars and pedestrians on and off

## Installing

With the game closed, copy the contents of `mod-pronto` (the ready-made mod) into the `vodka v0.4.13` folder; the `mods`, `scripts` and `plugins` folders merge. `mod-pronto` exists only in the local copy, never on GitHub.

## Documentation

**Discoveries**

- [GTA VI file formats](docs/FORMATS.md): RSC8, drawables, textures, collision, types
- [How the game and VISE behave](docs/GAME-AND-VISE.md): limits, functions, crashes and addresses
- [A map as a real DLC pack, without VISE](docs/DLC-PACKS.md): the game's own DLC list, step by step, and what fails
- [An empty world for another map](docs/QUIET-WORLD.md): no Leonida, people, traffic, phone, messages, fog, names or icons
- [A new game that starts in the new map](docs/NEW-GAME.md): no scene, no mission, Jason; the black screen, and a crash explained
- [Starting the game without its own map](docs/LEVEL.md): what a level is made of, and how Leonida is left out
- [Static collision](docs/STATIC-COLLISION.md): GTA V's own ground, surfaces and marks in the game's own list
- [Ladders](docs/LADDERS.md): climbing with GTA VI's animation
- [Water](docs/WATER.md): lakes and rivers of the game's own water at any height, without the sea
- [Wires](docs/WIRES.md): power lines as GTA VI's own wires
- [Moving things](docs/ANIMATED.md): signs, running lights, falls, fountains and windsocks that move by themselves
- [Name plate](docs/NAME-PLATE.md): the name of the place above the minimap
- [Police stations](docs/POLICE.md): patrol cars, officers and the scenes they play
- [Police that come](docs/LAW.md): jurisdictions, and how a county was moved to the ported map
- [The roads of GTA VI](docs/ROADS.md): the format the native traffic reads, and GTA V's roads in it
- [Decals and mixed ground](docs/DECALS.md): the game's own decal material
- [Props that move, bend and break](docs/PROPS.md): the fragment format, and GTA V's props in it (work in progress)
- [Animals and people](docs/LIFE.md): GTA V's scenario points with GTA VI's animals and scenes
- [Death and cameras](docs/DEATH-AND-CAMERAS.md): getting up where you fell, and the camera at the start
- [Tools](docs/TOOLS.md): what each script does
- [History](docs/HISTORY.md): what was tried, what failed and what worked

**How the maps are made**

- [How it works](docs/HOW-IT-WORKS.md): conversion, tiles, collision, streaming
- [Night lights](docs/LIGHTS.md): how the game draws distant lights, and how ours were added
- [3D pause map](docs/PAUSE-MAP.md): the format found, and the plugin
- [Interior and traffic](docs/INTERIOR-AND-TRAFFIC.md)
- [Sandy Shores](docs/SANDY-SHORES.md): what the second map needed; its tools are in `maps/sandy-shores`
- [Building it again](docs/BUILDING.md)
- [Tests and known issues](docs/TESTING.md)

## Licence

[MIT](LICENSE) for the tools, scripts, plugins and documentation written for this project. It does not cover third-party code, nor the names, screenshots and game content of Grand Theft Auto, which belong to Rockstar Games / Take-Two. This project is not affiliated with them.

## Third-party code

`tools/vtile` needs a texture layout module, `src/texture.rs`, that came from VODKA. It is not included, because its licence could not be confirmed, so `vtile` does not build from this repository alone. `tools/cwx` uses the CodeWalker library, which is not included.
