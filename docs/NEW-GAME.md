# A new game that starts in the new map

Without Leonida (see [Starting GTA VI without its own map](LEVEL.md)) a new game never ends its loading: the story puts the player at about (-1782, -1909), waits for the place of the prologue, and that place is not there. A save made in Leonida waits in the same way. The plugin ends that wait. The new game then begins as Jason in the alley where San Andreas begins, with no scene and no mission. Seen in the game on 2026-12-28, build 1.0.2.1.

Switch: `vdlc_newgame_at.txt` next to the plugin, `x y z heading`. Without the file nothing is changed.

## The steps (`new_game` in `plugin-dlc/src/lib.rs`)

| Step | What | By |
|---|---|---|
| 1 | Notice it: the player is within 60 m of the story's start, or 15 s after the player exists the loading screen is still on and the player is far from the new map | `GET_IS_INITIAL_LOADING_SCREEN_ACTIVE` 0x3CCDFF0 |
| 2 | Close the scripts' curtain, take the player to the place | 0x3DDC2B0, `START_PLAYER_TELEPORT` 0x4509330 |
| 3 | End the loading picture, let go of the story's place | `SHUTDOWN_LOADING_SCREEN` 0x4462B40, `CLEAR_FOCUS` 0x445C750 |
| 4 | New game only: Lucia becomes Jason (0x072B3FF4) | `_CHANGE_PLAYER_PERSCHAR_ASYNC` 0x44FCE20 |
| 5 | Take the player to the place once more: Jason is put where he lives in Leonida | as in 2 |
| 6 | End the scripts' requests for a dark screen | `_REVOKE_SCREEN_FADE_OUT` 0x3CD6350 |
| 7 | Level the camera (it looks down after the fall), open the curtain, end the spinner | 0x3CD6210, 0x1D87EB0, 0x44BCCC0 |

The story's script goes on waiting. That is why no scene and no mission begin. Ending that script instead made the game stop responding.

## The dark screen

- A script asks for darkness with a number of its own and only the same number ends it. The table (`[g+A9EC928]`, channel 3) also keeps **which script** asked, so a request made by another script does not end it.
- Duration is a whole number of milliseconds, not a float. `1.0f` read as an integer is about 12 days.
- Even with that table empty the screen stayed black. The engine has one curtain for each kind of user, 0x14 bytes each from 0x98C13D0: byte 0 = open wanted, byte 1 = held closed, +4 = time. The number of the one in use is at 0x98C1420. The scripts' curtain is number 2.
- Open: 0x1D87EB0 (ms, colour pointer, curtain, 0). Close: 0x3DDC2B0 (ms, 1, colour pointer, curtain, 0).

## A crash we made ourselves: 0x558F29B

The game ended 10 to 20 s after a new game began, in the sweep of the scripts' own memory. In the crash report the sweep met an object without a type.

Cause: functions we switch off were all answered with a zero written to the place of the result (`ctx + 8`). Five of them have no result, and then an old address stands there. The zero went into the scripts' memory. The plugin now looks whether the function itself writes a result (`mov rcx, [rsi + 8]` before its last jump) and otherwise writes nothing. Four new games after this change ran without the crash.

## Testing without touching real saves

`SUSPECT_NATIVE_DATA_DIR` alone is **not** followed by Suspect Native 3.0.1: it saves in its home folder. Set `SUSPECT_NATIVE_HOME` to a folder for tests, copy the saves there, and read in the new log which folder is used before anything else is done. Our first tests did not do this and overwrote an autosave.

The quickest way to a new game is a copy of an existing save and *Game > New Game* in the pause menu. With no saves at all the game first shows its settings and the legal terms, which are for the player to accept.
