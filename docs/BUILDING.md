# Building it again

The scripts use the working folder `D:\VC2VI`. You need Python 3, Git Bash, Rust, .NET and both games installed.

```bash
bash tools/prep_all.sh           # after exporting from GTA V with tools/cwx
bash tools/build_everything.sh   # tiles, interior, collision, types and script (game closed)
python tools/maptile.py out/maptile
python tools/gen_npcs.py
python tools/make_lodlights.py 752494000 752498000 out/lights && python tools/lodlight_check.py   # night lights, see LIGHTS.md
(cd plugin/vc2vi_map && CARGO_TARGET_DIR=D:/VC2VI/plugin/target cargo build --release)
bash tools/run_game.sh           # installs (tools/install.sh), starts the game and continues the save
```

`maptile.py` needs stock sea tiles as a template. `tools/maptile_dump.py` saves them from the game's memory, with the map open over the area.

## Testing

- `tools/goto.sh x y z heading picture.jpg`: takes the player there and takes a picture
- `tools/drop_test.sh`: drops the player and says whether they stand or fall
- `tools/game.ps1 start|stop|key|turn|shot|wheel`: open, close, key, camera, picture and zoom

## Rebuilding only the looks

If only the looks changed: `build_all.sh`, `build_interior.sh`, `build_far.sh` and then **always** `embed_all.sh`. The collision is inside each tile, and a tile rebuilt without this step has no ground. `build_missing.sh` rebuilds only the tiles listed in `out/missing.txt`.

After `build_far.sh` and `build_far_bounds.sh`, always run `build_hills.sh`: the hills are added again on top of the far scenery list.
