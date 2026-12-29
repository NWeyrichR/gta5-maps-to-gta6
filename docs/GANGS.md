# Gangs

- **Weapons:** VI gives each person model a kit from a list of 569. `pop.py` (`KITS`) chooses the kit nearest to what the gang carries in San Andreas. No script hands out weapons.
- **Land:** gang members stand only in their own districts, from San Andreas' own population zones.
- **Recruiting:** `plugin-dlc/src/gangs.rs`. G near a member of the Grove Street Families takes them along, H sends everyone home. It uses the game's own groups: followers walk, shoot and get up again by themselves.
- **Rivals harass, they don't attack:** up to five Ballas or Vagos within 18 m walk up, take a side each around the player (`TASK_FOLLOW_TO_OFFSET_OF_ENTITY`, 1.8 m) and go along when the player walks. They leave after two minutes or 35 m. Their relation to the player is 3 (neutral): 5 (hate) makes VI's people attack at sight.
- **Provoked:** a member hurt by the player, aimed at, or shots within 30 m set the relation to 5 for the whole gang. One minute after the last provocation it goes back to 3. Whoever starts a fight without that is held back.
- **Not there yet:** the swearing. In VI a line of speech is a reference to an audio asset, not a name as in V; it comes with San Andreas' own voices.
- **Trap:** the group functions need a running script with a handler; called from anywhere else they do nothing. The player's own group has 0 in its first cell, which is not an error.

Tested: recruiting, following, fighting along, letting go. Rivals: 40 s beside them without a blow, they follow a walking player, fight after one of them is hurt, calm down after a minute. Not tested: aiming and shooting as a provocation, Vagos, followers in cars, long walks, seven at once.
