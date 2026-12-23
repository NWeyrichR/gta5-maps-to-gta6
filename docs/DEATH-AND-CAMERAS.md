# Death, cameras and the start of the game

## Calm death (`vc2vi_death.luau`, key O)

Aim: no "wasted" screen, no colour change, no slow motion, no loading; the player gets up where they fell. **Not proven yet**: the last version fixed the call below and still has to be tried.

- every tick while dead: `GRAPHICS::ANIMPOSTFX_STOP_ALL`, `GRAPHICS::CLEAR_TIMECYCLE_MODIFIER`, `MISC::SET_TIME_SCALE 1.0`
- after 60 ticks: `NETWORK::NETWORK_RESURRECT_LOCAL_PLAYER "v3,f32,i32,i32,h,b->"`. The handle is 16 zero bytes. This version of VISE refuses the type `_` in a signature.
- `CAMERA::_FORCE_CINEMATIC_CAM_RENDERING false`, `CAMERA::_FORCE_CINEMATIC_VEHICLE_CAM false`, and `_TRIGGER_CINEMATIC_CAM_EXIT` while one is on

O turns all of it off and on again.

## Known problem: the game's own respawn hangs

With Leonida's scenario regions left out (see [LEVEL.md](LEVEL.md)), the normal respawn ends in a black screen: the respawn points were in those files. The player stays at 915 3341 and scripts stop. Calm death has to catch every death, or the points have to be given back.

## The camera that shows Leonida at the start

It is not part of the loading. It is the establishing camera of the same respawn system: it hangs near `655 3455 125` and `980 3400 40` while the player waits at `915 3341`, from about tick 95 to tick 1132, with the game camera off. Nothing depends on it, so it can be hidden. Not done yet.

## The view over Leonida while the game starts

A black screen until there is ground under the player, with the game's own fade:

- on: `CAMERA::_INITIATE_SCREEN_FADE_OUT "i32,i32,i32,i32,i32,b,i32,i32->"` with 0, 0, 0, 0, 0, false, 0, 0
- off: `CAMERA::_REVOKE_SCREEN_FADE_OUT "i32,i32,i32->"` with 0, milliseconds, 0. Other values in the last place closed the game.
