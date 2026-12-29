# Gangs

- **Weapons:** VI gives each person model a kit from a list of 569. `pop.py` (`KITS`) chooses the kit nearest to what the gang carries in San Andreas. No script hands out weapons.
- **Land:** gang members stand only in their own districts, from San Andreas' own population zones.
- **Recruiting:** `plugin-dlc/src/gangs.rs`. G near a member of the Grove Street Families takes them along, H sends everyone home. It uses the game's own groups: followers walk, shoot and get up again by themselves.
- **Trap:** the group functions need a running script with a handler; called from anywhere else they do nothing. The player's own group has 0 in its first cell, which is not an error.

Tested: recruiting, following, fighting along, letting go. Not tested: followers in cars, long walks, seven at once.
