# Night lights

How GTA VI draws lights far away, and how North Yankton uses the same system. Found on 22 December 2026 on build 1.0.2.1, with VISE 0.9.5. Addresses are offsets from the start of the executable.

## Result

The 252 outdoor lamps of North Yankton are in the game's own light files. They show from close up to several kilometres, light walls and snow, and a small script only fills in the few lamps around the camera. By day they stay on, but the daylight hides them.

Same cameras, same settings, measured before the clip planes and the close-up lights were added. "Dark" is a run where the game discarded our file; "lit" covers the last two versions, which differ only in the strength of the traffic lights.

| Camera, 23:00 | Dark | Lit |
|---|---|---|
| Farm | 108.9 FPS | 107.8 to 116.7 |
| Cinema | 84.2 | 83.0 to 84.5 |
| Railway crossing | 83.2 | 84.0 |
| Street | 47.9 | 47.8 |

These are one to three readings each, so differences of a few FPS mean nothing. The cost is too small to see.

![Street](photos/night-street.jpg)
![Under a street lamp](photos/night-lamp.jpg)
![Farm](photos/night-farm.jpg)
![The town from 800 m](photos/night-distance.jpg)

## How the game does it

Lamps are not lit one by one. Map files (`CMapData`) carry tables with one column per property, and the lamps are sorted into small groups with a box each. The game discards whole files, then whole groups, and only then looks at single lamps. That is why files with up to 21,830 lamps are cheap.

The files come in pairs:

| File | Content |
|---|---|
| parent, "DIST" | position, colour, intensity |
| child, "LOD" | direction, range, cone: the light that falls on walls and ground |

In `levels.rpf` we found 5,660 such files with 270,994 lamps (the scan stopped at 31.4 GB). Each pair has a category:

| Category | DIST drawn up to | LOD drawn up to |
|---|---|---|
| 0 | 3,000 m | 500 m |
| 1 | 6,500 m | 1,500 m |
| 2 (ours) | 10,000 m | 3,500 m |

The table is at `6b526c8`. The fade-out takes 100, 100 and 150 m on the LOD side. The fade near the camera is switched off (both limits are 1.0), so the lamps also work close up.

The columns are listed in [FORMATS.md](FORMATS.md).

## How we got our lamps in

1. **Replace, do not add.** VISE skips new `.zmap` files. It only swaps a stock map when type, 64-bit name and resource version match. We use the pair `05ec314000e49508` (DIST) and `ac2e165c8593e29a` (LOD): category 2, always loaded near the island, only 16 lamps. Those 16 (a lighthouse and buoys) are kept. The 41 indoor lamps of the bank are in the same files.
2. **A file name for a hash.** The real names of the two files are unknown. `tools/namefor` inverts MurmurHash3 and finds a 16-character name with the same 64-bit value.
3. **Write the tables.** `tools/make_lodlights.py` rebuilds both files from the stock ones. Intensity is GTA V's × 80. Traffic and crossing lights get 30% of that, or they paint the trees red.
4. **Points with a clip plane.** Every spot is written as a point plus a plane facing the way the lamp points, so it only lights what is in front. Ordinary points get a plane 15 cm above them, which keeps the light off the roof. Planes are relative to the lamp: lit is where `x*a + y*b + z*c + d > 0`.
5. **Fill in close up.** The game leaves a distant lamp out while the camera is inside its volume (we assume a real lamp takes over there in the stock game). `vc2vi_probe.luau` then draws an ordinary light with the same colour, range and power, from the `CLOSE_LAMPS` table that `make_lodlights.py` writes. Outdoor lamps are filled in only after dark (17:30 to 7:00, with a fade); the bank's at any hour.
6. **Move the box.** The game streams and culls a map by a box in its own table, not by the one in the file. `plugin/vc2vi_map` stretches the two boxes. It writes only when the file comes from the mod and the box is exactly the stock one.

## Traps

| Symptom | Cause |
|---|---|
| `map override requires matching stock hash64 and RSC8 version` | stock maps are version **3**. The 0x7A inside the page is something else |
| `file truncated before RSC8 pages` | VISE wants the file at least as large as its pages, but the game inflates it. A *stored* deflate stream suits both |
| Game closes at random while loading, at `1cd7f47` or `1cd7f83` | header `+0x4E` is the number of 4 KB pages kept after loading. We had copied the 1 of a small file, so the rest of ours was given back and overwritten 80 ms later |
| Orange lamps are blue | the low byte of the colour is **red** |
| All lamps vanish when the camera turns | the box in the game's table was still in the south-west |
| Light patches on roofs | no clip plane; `DRAW_LIGHT_WITH_RANGE` also goes through roofs |
| A lamp near you blinks about twice a second | the script skipped drawing in the tick that rebuilds its list; a script light must be drawn in every tick. `tools/flicker.py` measures this |
| A lamp flashes for one frame when you cross its range | the script's camera position is one frame old; it now steps ahead by the last movement. A faint single-frame change can remain |
| A lamp goes dark when you walk up to it | the camera is inside its volume. The state byte makes no difference; content type 131072 turned all our lamps off |

`+0x4E` matches the rule in 470 of the 472 stock files tested. The other two have 0, which keeps everything.

## Tools

| Tool | What it does |
|---|---|
| `make_lodlights.py DIST LOD outdir` | writes the two files. Offsets in `levels.rpf`, in hex; `GAIN` sets the strength |
| `lodlight_check.py` | checks both files against the stock pair; run it before every test |
| `lodlight_scan.py`, `lodlight_dump.py`, `lodlight_show.py`, `lodlight_pick.py`, `lodlight_cover.py` | find, list and compare stock light files |
| `lodlight_iso.py` | writes the stock pair unchanged in our packing, to tell a packing fault from a content fault |
| `lodlight_live.py`, `lodlight_state.py`, `lodlight_slot.py`, `lodlight_watch.py` | in the running game: registered tables, state of each lamp, box of the map, what happens to its memory |
| `catch.py seconds` | attaches as a debugger and prints address and registers when the game crashes |
| `sdis.py`, `ipl_state.py` | disassemble the file, following jumps; state of the map groups |
| `namefor/` | file name for a 64-bit hash (Rust, 1.5 to 4 minutes per name) |

To build: `python tools/make_lodlights.py 752494000 752498000 out/lights`, then `python tools/lodlight_check.py`. It needs `out/lights/names.txt`, one line per file: hash, space, name from `namefor`.

## Limits

- The offsets, the two map slots and the plugin are for build 1.0.2.1. On another version the lamps may only show towards the south-west, or not at all.
- The lamps have no switch-off time and do not blink.
- `NATIVE_LAMPS = false` in `vc2vi_probe.luau` draws the lamps by script again, as before. Remove the two `.zmap` files as well, or both are drawn.
- The filled-in lights have no clip plane, so they can light a roof while the camera is within the lamp's range.
- Narrow beams (below 40 degrees) are now wider and 40% shorter than in GTA V.
- Tested only at the points in [TESTING.md](TESTING.md), in one session of a few minutes after the last change.
