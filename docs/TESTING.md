# Tests and known issues

Tested on 21 and 22 December 2026, at 1280x720 on an 8 GB card: 85 to 125 FPS in the pictures, 60 in the menu (the menu's own limit).

| Test | Result |
|---|---|
| Pause map, at 4 zoom levels | terrain, roads, bridge and houses in the right place |
| Bank: stand, walk, bump into a wall | passed |
| Bank: blue floor | fixed |
| Brad's grave | visible, with headstone and earth |
| Edge of the snow, up close and along the road | no strips, no dots |
| Traffic | 6 cars and up to 6 pedestrians, no failure when creating them |
| Car at 70 m/s for 2 km (test made before this version) | did not fall |
| Cemetery and town lights at night (22 Dec) | at the top of the pole, lit from afar |
| Night lights, 9 cameras in 6 directions, 60 m to about 1,000 m (22 Dec) | lit in all of them |
| Night lights at 13:00 | not visible, as wanted |
| Trip to Leonida and back; the lighthouse and buoys that share our file | still lit, no crash |
| Hills: player dropped at 5 points (22 Dec) | landed on top at all of them |
| New traffic: 900 m in a stolen car (22 Dec) | no collision, cars overtake |

## Pictures

![Pause map](photos/pause-map.jpg)
![Bank](photos/bank.jpg)
![Bank gate](photos/bank-gate.jpg)
![Brad's grave](photos/brads-grave.jpg)
![Road](photos/road.jpg)
![Traffic](photos/traffic.jpg)
![Street at night](photos/night-street.jpg)
![Farm at night](photos/night-farm.jpg)

## Known issues

- **Traffic:** only on the main road. Cars go round stopped obstacles, but do not enter side streets.
- **Pause map:** the coast is blocky, because it follows the 200 m tiles. The palette's pure white has no shading, so the terrain is light grey.
- **Game version:** the plugin only acts on build 1.0.2.1. On another version the island disappears from the pause map; nothing else depends on it.
- **Death zone:** the exact border at sea is not known.
- **Leonida:** still visible when flying high or from the top of the hills.
- Thin dark seams on some snow mounds.
- Tile 16,-24 has too many triangles: its snow bushes have no collision.
- The tests used the player's normal save. Autosave puts the character on the island.

## A tile built whole while its detail file is still there

A tile has two parts: `tiles` (seen from afar) and `detail` (small things, loaded close by). When only the first is rebuilt, everything small stands twice, which shows wherever a piece was replaced: GTA V's grey dumpster inside GTA VI's blue one. `remaster.sh` builds both. Files of a tile that the new build no longer makes (`_f`, `_g` ...) have to be moved away as well. Seen in the game on 24 December: one dumpster, one fence.

## The whole northern map with HD textures, 24 December 2026

322 tiles rebuilt with textures from the pools, GTA VI's fences, bins and plants, and the parts of breakable objects on their bones. Installed size 7.4 GB before, 3.5 GB now. 1280x720: Paleto Bay 84 to 87 FPS, Sandy Shores 86 to 97. Lamp arms are at the top of the poles in Paleto Bay and Sandy Shores; traffic lights were not looked at yet.
