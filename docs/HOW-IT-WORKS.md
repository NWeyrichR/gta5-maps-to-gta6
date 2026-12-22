# How it works

## Position

`VI x = V x - 800`, `VI y = V y + 9350`, `VI z = V z - 28`.

## The path of the files

1. `tools/cwx` (C#, uses CodeWalker) reads GTA V and writes meshes, textures, lights and the interior as plain text.
2. `tools/ny_split.py` cuts everything into 200 m tiles.
3. `tools/ny_build.py` writes each tile as a GTA VI drawable (`.zdr`): meshlets, textures (`vitex.py`) and shaders.
4. `tools/ny_bound.py` and `embed_bounds.py` make the collision and put it **inside** the drawable. A loose `.zbn` is accepted, but the game does not use it.
5. `tools/make_ny_ztyp.py` registers the models (`.ztyp`).
6. `scripts/vc2vi_probe.luau` creates and removes the tiles as the player moves.

## Near and far

- **Full tiles** near the player.
- **`vc2vi_farl`**: simple version of the same tile. **`vc2vi_faro`**: the surroundings, up to the horizon. Both have collision, so a fast car does not fall through.
- The script picks the loading order by where the player will be in 2 to 7 s. A tile is born 200 m below and comes up finished, so nothing is assembled in front of the camera.

## Textures that looked wrong from afar

In GTA V, the edge of the snow, tyre marks and dirt fade out through vertex transparency. The shader used in VI can only show or hide each point, so those pieces turned into whole strips.

Fix (`fade_levels` and `fade_texture` in `ny_build.py`): 5 steps, each with a copy of the texture that shows 20, 40, 60, 80 or 100% of it, in soft-edged patches. Each mip level has its own patches, so the share also holds from afar.

## Details that cost time

- In the model's box list, the **overall box comes first**. In the wrong order, the ground vanishes near the camera.
- The limit is 65535 triangles per part of the collision.
- Thin branches: `fix_alpha.py` keeps the same visible area in every level of the texture.
- Angles in the script are in radians: `atan2(-dx, dy)`.

## Ground with four textures

GTA V's ground blends four textures. The weight comes from the green (g) and blue (b) of the second vertex colour: `(1-g)(1-b)`, `(1-g)b`, `g(1-b)`, `gb`. In the `2tex_blend` shaders, where the alpha of the first colour is 0, g and b come from a mask (`lookupsampler`, second texture coordinate, one repeat every 100 m).

The VI shader used here has only one texture. `terrain_layers` in `ny_build.py` cuts the triangles where the blend changes and draws the upper layers with dithered transparency.

## River ice

The dark parts of the ice are dithered (30% covered) over a dark blue bed (`vc2vi_riverbed`, made from the ice texture itself) 0.7 m below. The snow on top stays opaque, and the collision stays on the ice.

## Hills, lights and holes (22 December 2026)

- **Leonida on the horizon:** the island cannot go farther out. At 3400 8500 the game itself kills the player in about 60 s, and the same happens at 5600 4250 in the east. `SET_ALL_MAPDATA_CULLED` does not hide the city in this version. Solution: `tools/make_hills.py` copies the two western hills of GTA V (`plg_02_mountain_04/05`), 900 m to the east and turned for the south (`vc2vi_farh`). They sink into the field on the island's side and become a cliff down to the sea on Leonida's side.
- **Light at the foot of the pole:** in GTA V the position of a light is relative to a bone of the model (`BoneId`). The exporter ignored that, which put 48 of the 252 lights in the wrong place.
- **Distant lights:** the 252 outdoor lamps are in the game's own light files, which also light walls and snow. See [LIGHTS.md](LIGHTS.md). Until then a script drew them whenever it got dark.
- **Holes in the fields:** a large triangle crossed the edge of its tile and vanished when the full tile came in. `make_far.py` now repeats the overhang in the neighbouring piece.
- Do not reload `vc2vi_probe.luau` with the game open: it creates a second copy of the island and the game may close.
- The western hill's mesh ends in a slanted edge (`mesh_end`), so the height drops to zero before it; otherwise the hill ends in a wall. A third copy closes the north-west.
- `tools/build_far_part.sh` rebuilds only the pieces listed in `out/far/changed.txt`.
- The gaps with water behind the northern fields (2300 5650, for example) already exist in GTA V.
