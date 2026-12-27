# A map as a real DLC pack, without VISE

Seen working on 2026-12-27 with game build 1.0.2.1 on Suspect Native 3.0.1: a street of GTA San Andreas (100 objects, 44 models, 130 textures, collision)
stands in the world as a pack in the game's own DLC list. No file of the game is changed. The game streams models, textures, collision and distances itself.
All addresses are relative to the start of `game_scarlett_master.exe`, build 1.0.2.1 (PE timestamp `0x6AF783D4`).

The files inside a pack come from [v2vi](https://github.com/fastlorenzo/v2vi) (MIT) and its converter. v2vi gets its pack into the list by editing
`appdata0.rpf`; the plugin in [`plugin-dlc`](../plugin-dlc) does it in memory instead.

## The way in

| step | function | what matters |
|---|---|---|
| 1. open the archive | `0xFC21C0(out file, path, 0)` | the path must begin with `G:/`, the game's folder |
| 2. make a package of it | file vtable `+0x08` `(file, out package, 0, 0, 0, 1, 0)` | the sixth argument **1** ties the package to its file (`file +0x58`) |
| 3. give it a drive | package vtable `+0x3B8` `(package, "name:/")` | as `story000:/` and the others have one |
| 4. add it to the list | `0x2759E60(manager, "name:/", 0, options, 0, 0)` | kind 0; the options byte is 31 for the game's packs (bit 0 set up now, bit 1 has a drive already) |
| 5. set it up | `0x1E405F0(manager, 0, 0)` | reads `setup2.xml`; the entry's state goes to 2 |
| 6. carry out its change sets | `0x275AEF0(manager, id)` | id = u32 at `+0x140` of the entry. Opens the inner archive |

All of it happens at the end of the game's list function `0x1E19350`, the **second** time it runs (while the story loads, after the game's own packs).
The entries lie in an array at manager `+0x10`, 0x200 bytes each, count at `+0x0C`, their path at `+0x198`.

## What does not work, and why

| tried | result | reason |
|---|---|---|
| kind 1 or 3, "a folder with `dlc.rpf`" | no pack, no message | if the folder exists as a real folder, the game keeps the folder's path and tries to open that as an archive |
| kind 1 with the full path of the archive | crash at `0x2759518` | the leftover code is broken: when it lets go of `extra:/` it deletes the open archive twice (`0x27594D8`). VI's own packs never use it |
| an archive on another disk (`D:/...`) | opens, then crash in `suspect_native.dll+0x799B69` | paths outside the game's folder get an ordinary file handle; the engine's streaming expects its own file object |
| sixth argument 0 in step 2 | crash at `0xDAB718` | the streaming looks the package up by number (`0x4EFC9F0`) and finds none |
| step 6 while the world is loaded | crash | do it while loading |
| only steps 1 to 5 | pack in the list, nothing in the world | the change sets are a step of their own (`0x1D4D1C7` calls it for the game's packs) |

## Signature

`0x28CE530` checks the signature of an archive's table. The plugin answers "good" only for archives with 0 in the u64 at `+0x10` of their header.
All 587 packages of the game that were looked at have a number there, so they are still checked. The builder writes the 0 into the inner archive; the outer one has it already.

## Notes for a plugin on Suspect Native

- The game is the program itself there, with the same addresses as the Xbox executable, whose code can be read with an ordinary disassembler.
- `SUSPECT_NATIVE_MODS_DIR` names the folder for DLLs, default `%LOCALAPPDATA%\Suspect\mods`.
- `VirtualQuery` takes many milliseconds: memory is one huge region. Checking addresses with it made the game stand still, and the engine ends a game that does so for 30 s. `ReadProcessMemory` on the own process is quick.
- The game's script functions can be called straight from a hook on the script interpreter `0x3DE2550` (thread `+0x10` is 1). Arguments are cells of 8 bytes; handles and vectors take two.
- For study, the plugin takes orders from `vdlc_do.txt`: `call <function> <arguments>` and `read <address> <bytes>`. Each step above was tried that way in the running game, without a restart.
