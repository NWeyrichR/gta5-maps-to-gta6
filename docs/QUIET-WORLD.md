# An empty world for another map

What the DLC plugin (`plugin-dlc`) does so that nothing of Leonida shows up beside our own map. Addresses are for game version 1.0.2.1, relative to the start of the image. The lists it reads are in [`plugin-dlc/settings`](../plugin-dlc/settings).

## Files of the level (`vdlc_level.txt`)

`0x53525C0(path)` is asked about every file of the level. Answer 0 and the file is left out. This is simpler than emptying packages later, see [LEVEL.md](LEVEL.md).

**`worldblips` has to stay.** Without it the story script calls a method on an object that is gone, about 100 seconds after the start (crash at `0x3DE5CEA`). Remove the icons as described below.

## Start and respawn

After loading, the script `story000` asks `MISC::_GET_ALL_RESPAWN_ANIM_SCENES_FOR_TYPE` (`0x3C19150`) for wake-up scenes. Answered with 0, the player starts at the saved place, and the normal respawn after death works.

It then loads a scene at 47, 151, 58 and shows it for about 8 seconds (the camera with the hints). Between `LOAD_SCENE_START` (`0x44607C0`) and `CLEAR_FOCUS` (`0x445C750`) the plugin holds back `0x3CD6350`, which ends the black screen. So the screen stays black until the player is seen.

## Every frame

| What | How |
|---|---|
| no people, parked cars, traffic | the density functions `0x4BD8960`, `0x4BDB5E0`, `0x4BDBD40`, `0x4A908C0`, `0x4A90FD0`, `0x4A92990` with 0 |
| no trains, boats, police | `0x4A90F80`, `0x4A90F30`, `0x4BD5F60` off, every 2 s |
| no phone, no character wheel | `DISABLE_CONTROL_ACTION` (`0x4BC94F0`) for the names in `vdlc_keys.txt` |

Do not use `SET_ALL_VEHICLE_GENERATORS_ACTIVE` (`0x4A8DF50`): it takes no argument and turns all of them **on**. `0x4A8DE20` crashes if called before the world exists. `DISABLE_VEHICLE_DISTANTLIGHTS` is an empty function.

## Functions that do nothing (`vdlc_off.txt`)

Relationships, the settings that allow messages at the edge of the screen (`0x44BECB0` and its neighbours), and the script's functions that put icons on the map.

## The pause map

- **Fog over places not visited.** `SET_MINIMAP_HIDE_FOW` does not clear the pause map. The game's own way does: `SET_MINIMAP_FOW_REVEAL_COORDINATE` (`0x44C26C0`: x, y, map key). The key is not 0. It is the first u32 of the node in the table at `[g+7BC7EA8]` (+0x120 list, +0x128 count). A point every 50 m over Leonida and every 200 m over the sea is enough: 198,180 calls, about 0.1 s, once. At 100 m a strip stayed dark. This changes the progress that the game saves.
- **Names.** `[g+74572D0]` -> `+0x199D0` -> `+0x20`: list +0x88, **u16** count +0x90, u16 room +0x92. Count 0 means no names. Written as a u32 it would destroy the room.
- **Icons.** All of them are made by `0xC1C150(manager, style, place)`, which may answer 0. The plugin looks at the return addresses (`vdlc_icons.txt`): `c1a0cd`, `c1a573`, `c1a797` and `c19dcc` are places of the world. `1b19191` are the player's **own** markers, leave them alone.
- **Open:** one thin border line around a part of Leonida, seen only when zoomed far out. Not the cause: the lists +0x58, +0x68, +0xA8, +0x128, +0x138 of the object above, nor the five icons the map screen makes itself (`5845e05` to `5845f5b`).

## Checked

Standing still for more than three minutes: no crash, no message. The wheel and phone keys do nothing. Incoming calls were not provoked, only none came.
