# History

Times are in Brasília time. It includes what went wrong, so nobody has to repeat it.

## 20 December 2026, evening: which map, which format

- The idea started as bringing Vice City over from GTA IV. It became North Yankton, straight from GTA V, as an island at sea.
- **Our own `.zmap`:** the game registers it and never loads it, because it only asks for maps from a precomputed grid. Four versions together crashed the save. New route: a script creates the pieces.

## 21 December, small hours: the first model

- **Packing:** about 6 rounds of crashes until raw deflate with the version in the sizes was found. Proof: a repacked stock tablet appeared.
- **Invisible model:** it was the layer byte in the vertex colour.
- **Textures crashing the game:** size of zero, a block straddling 64 KiB, repeated names and a shared list. Four different causes.
- **No colour:** solved by using the soda machine's shader.
- **Cracks and shards:** position encoded wrong, and the first meshlet field misunderstood.

## 21 December, morning and afternoon: a piece of the map

- First tile, in place of the model of a TV cable box. It vanished because of that object's small box. The plugin that enlarged the box worked, but was not enough.
- **Our own `.ztyp`:** the version (0x7A) and the name field (+0x78) were corrected, and it still failed. It only worked after moving from VISE 0.7.1 to 0.9.5.
- **Only hay and ground showed:** 1 of 21 map files had been exported. After that, a second count let only 2 parts per tile be drawn.
- Tiles floating on the sea: they are now pinned.
- Memory full with 27 tiles: they now exist only near the player.

## 21 December, late afternoon and night: playable

- Tests began to run by themselves: open, load, photograph and close.
- **Ground vanishing up close:** the overall box was at the end of the list.
- **Collision:** the loose file was accepted and ignored. It goes inside the drawable.
- **Death after 1 minute:** a zone at sea. The island was pulled from 5600 to 4500. Tests of 56 s had wrongly said "safe".
- Streaming rewritten: from 3 minutes to 10-15 seconds.
- Bank, Brad's grave, traffic and the island on the pause map.
- **Pause map:** new files did not appear because the grid is made before them. Solved by packing the terrain into the sea file, plus a plugin. The rows run north to south; the first version was mirrored.

## 22 December: finishing

- Snow with its four textures, see-through river ice, vault walls back (they had been left out by mistake, because of their names).
- Names on the map: first they were markers, but the request was for text. Redone with the game's own labels.
- A stolen car took the player to the hidden depot. Bouncing people: the script was fighting the game over their height.
- Driving rewritten: a speed for each bend, wheel correction, overtaking.
- Lights in the right place and lit from afar, hills in front of Leonida, holes in the fields closed.
- Documentation, place names and in-game text moved to English.
- Night lights moved from the script to the game's own light files. New files were ignored, so a stock pair is replaced. It crashed five times before the cause was found: the number of pages kept after loading.

## Wrong diagnoses

- The patch near the snow was read as level of detail, then as heat haze. It was the vertex fade, which the exporter threw away.
- "Tested and safe" with less than 80 s of testing was worthless.
- A picture without Leonida proves nothing if the camera is in the wrong place; neither does one with it, if the player has respawned there.

- Light files: "the size is wrong", "more than 16 groups" and "the type tables are freed" were all guesses that did not hold. Watching the page from the moment it loaded showed the damage 80 ms later, always from 0x1000 on.
- "The game switches these lamps off near the camera" was wrong too: the camera was facing away from the file's box.

## Where help came from

- [AmericasM](https://github.com/Vonsek/AmericasM): collision, `.ztyp` version and archetype fields.
- FasterMP: model tables in memory, and the box being copied at creation.
- GTA6-Asset-Info (SixNG notes): the basis for drawables and textures.
- 6to5m, CodeWalker, VODKA and VISE.
