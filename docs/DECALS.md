# Decals and mixed ground: GTA VI's own material

GTA V lays sand, cracks, painted lines, stains and wall dirt over the ground as separate transparent pieces, and mixes four textures per ground piece. The first versions of this port drew all of that with a normal material and an **alpha test**: a texel is there or not. Soft edges became hard "teeth", so fading was faked with five dithered copies of each texture. It looked wrong close by and cost many materials.

## What GTA VI does

Its shader list (`common.rpf`, the shader preload list) has a whole family for this: `standard_decal`, `standard_decal_blend`, `standard_decal_blend_ground`, `standard_decal_hbb`, `standard_decal_ground`, `standard_2lyr_decal_blend_ground`, `terrain_decal_ground`, `standard_dirt_decal`, `standard_decal_normal_only`...

Every material record of a drawable says in which pass it is drawn:

| Offset | Meaning |
|---|---|
| `+0x00` | joaat of the shader's name (`standard_decal` = `0xE0B4C573`) |
| `+0x39` | bucket: 0 solid, 1 alpha, **2 decal**, 3 alpha test, 6 water |
| `+0x3C` | mask: the bit of the bucket + `0xFF00` (passes; `0x0800` = shadows) |

`prop_am_tv_cablebox_01a`, a small stock prop, has a part with `standard_decal`. Its texture slots have the same names as those of the normal material (colour `0xC8E8C282`, normal map `0x1E77BF4C`, shine `0xC6F46E79`), so it can stand in for it directly.

**Transparency = alpha of the texture x byte 3 of the vertex colour** (stream slot 1). That is the value GTA V keeps in its own vertex alpha, so it is copied as it is.

## What the converter does now (`ny_build.py`)

- Decals: record `standard_decal` of the cable box (`DECAL_DONOR`), bucket 2, passes `0xF700` (everything but shadows), GTA V's vertex alpha. No dithered copies.
- Ground: each triangle is drawn solid with its lowest layer. Every other layer lies over it with vertex alpha = its weight / (its weight + all weights below). That gives exactly GTA V's mix `(1-g)(1-b), (1-g)b, g(1-b), gb`. A triangle is only cut where the mask texture bends, because a straight change is interpolated by the game.
- Order inside a drawable: solid, alpha test, ground layers 1 to 3, decals.

Result on the tile with the most decals (Sandy Shores, 25_-28): 8 files became 6, with fewer triangles, and no hard edges.

`BLEND=0` builds the old way.
