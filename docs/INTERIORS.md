# Rooms seen only through the door

San Andreas' rooms are bigger than the houses they belong to. The wish was a portal, as in the Minecraft mod Immersive Portals: from the street the room is seen only through the open doorway, never beside the house, and one walks in without a loading picture.

## The idea

There is only **one world**. The room really stands behind its door, partly inside the neighbours' walls. What sticks out is cut away for the camera. So people, bullets, lights and physics need no copying between two worlds.

Each frame the plugin (`plugin-dlc/src/portal.rs`) cuts the room's triangles by five planes: four from the camera through the sides of the opening, and the wall. Inside, the room is whole and the street is cut the same way.

- The written memory has to be the engine's own working copy of the model. A write at the address the game shows for it is never seen. The list {64 KB page -> copy} is found once at the start.
- Each room mesh carries spare triangles (specks of 1 mm), which take the additional corners that cutting makes.
- A model made from the template holds three dead geometries (`0x1790`, `0x1830`, `0x18D0`). They are never relocated; leave them alone.
- A dark back is seen from outside only, so that no hole shows the sky.

This writes only into the running game's memory, and only to models of our own pack.

## Building

`int_all.sh` runs `interiors.py models`, `interiors.py world`, `portal.py` and `interiors.py pack`. `doors.py` and `entrances.py` find doors and what lies in the way, `black.py` takes out the small black rooms San Andreas put behind doorways.

## Tried before

VI's native entity sets can switch parts of a room, but only as a whole piece. A room bigger than its house needs a cut through the middle of a wall.

## State

105 doors work. Missing: doors of about fifteen rooms that have no measured doorway, people inside, upper floors.
