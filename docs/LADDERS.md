# Ladders

The player climbs GTA V's ladders with GTA VI's own animation: up from the ground, over the edge and onto the roof (tested at 4362 3902, 4.5 m high, with the W key).

![Climbing](photos/ladder.jpg)

A ladder is an **extension of the type file** (`.ztyp`), not of the model. Class `0x821D5421`, 112 bytes:

| Offset | Content |
|---|---|
| +0x08 | name |
| +0x10 | the top once more. It is **not** added to the other points: with it added the climber hangs beside the ladder |
| +0x20, +0x30 | bottom, top |
| +0x40 | normal: away from the wall |
| +0x54 | template: the joaat of a name in `ladders.meta` (`RungLadder` = `0x965832CD`, `RungLadder_AllowBehind`, `Embedded_RungLadder`, `Pool_StepLadder` ...) |
| +0x58, +0x5C | 0.0 and 1.0 |
| +0x60 | bytes 02 0E |

An archetype points to its list of extensions at +0x90 (offset << 20 | number of the block), with the count at +0x98 and +0x9A. The list lies in a block of type 7.

- `cwx ladders` writes GTA V's ladders (191 in the area), `make_ladders.py` puts them into type files for the tiles they belong to (117 on 35 tiles), `find_ladders.py` finds stock examples.
- For tests: `TASK::TASK_CLIMB_LADDER "h,b->"` and `PED::_IS_PED_CLIMBING_LADDER "h->b"`.

Sloping stairs need nothing of the kind: GTA V marks the stairs in its collision, and the mark is copied (see [Static collision](STATIC-COLLISION.md)). Not looked at in the game yet.
