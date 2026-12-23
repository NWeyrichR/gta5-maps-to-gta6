# Police that come: whose land it is

On the ported map the player could commit any crime and nobody came. The roads were there, officers in front of the station reacted, but no stars appeared.

## The cause

GTA VI asks first **which police force the place belongs to**: `LAW::_GET_JURISDICTION_AT_COORDS "v3->u32"`. On the ported map the answer was 0: no force, so no wanted level and nobody to send.

A jurisdiction is a *script area* that has a part of kind `0x67`. The game has 26 of them. Their number is the answer of the native:

| Area | Number |
|---|---|
| Vice City | `53D45990` |
| Mariana County (Keys) | `0812EE80` |
| Kelly County | `78A5CFCD` |
| Leonard County | `3241908D` |
| Hamlet | `57F0D646` |
| Ambrosia | `73D3DF94` |

## What did not work

- **An own area with a copy of the part** (`_CREATE_SCRIPT_AREA`, `_APPLY_PRESET_TO_SCRIPT_AREA`): the native then answers with the number of *our* area. The game has no police force of that number, so nothing happens.
- **Moving the stock area with `MISC::_SET_SCRIPT_AREA_SHAPE`**: closes the game without a word. The function frees the old shape, but the shape of a stock area lies inside a file of the game and cannot be freed.

## What works

Leonard County moves to the ported map. The pointer to its old shape (`area+0x18`) is set to 0 first, so the function has nothing to free, then `0x3C1A860` (`_SET_SCRIPT_AREA_SHAPE "u32,ptr"`) gives it a sphere over our map and puts it into the game's search grid again. Because it is still the same area with the same number, its police force, cars, dispatch rules and all other parts come with it.

The plugin does it from `vc2vi_law.txt`, one line per area: `x y z radius number` (hexadecimal). A sixth value, the kind of a part, makes an own area with a copy of that part instead (for tests).

Tested: an explosion among the officers gives three stars, the minimap flashes, sheriff's cars drive up, officers get out, shout and shoot.

`GET_PLAYER_WANTED_LEVEL` and `GET_WANTED_SCORE` go on answering 0 and -1 through VISE even with three stars on the screen. Do not test with them; look at the screen.

## Finding such things again

- `script_areas.py` lists all script areas of the running game with their parts.
- The number of a part's kind is what the function at `+0x20` of its table returns (`mov eax, kind`).
- When the game closes without an error, write a log line *before* each risky step: the last line names the guilty one.
