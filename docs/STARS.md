# Six wanted levels like San Andreas

VI's data already know six levels; nothing had to be scripted.

## Where it is

- **Levels:** a score for each. 0, 1, 400, 1000, 5000, 9500 and 17011. The highest score a player can have is 17010 (global `0x9E44CBC`), one short of the sixth star, so our copy asks for 16000.
- **Dispatch:** 88 responses -> phases -> requests -> units -> vehicle and crew. There is one phase for each level, and each phase lists its successors with a condition. A sixth needs a phase of its own, and its transition must stand before that of the fifth.
- **Units:** 52. VI holds a Rhino, APC, army Patriots, SWAT vans, helicopters.

`stars.py` writes our version: police, more police, helicopter, SWAT, FBI, army with Rhino.

## Nobody comes

Three separate reasons, each of which looks the same from outside:

1. **No force owns the land.** Police belongs to an area. `law.py` lays eight areas over the map, with the force's people, the response, stations and hospitals.
2. **Nobody knows who it was.** Blinking stars mean: a crime is known, the culprit is not. Adding points gives stars but no police. A test has to use a real crime report. With the report's byte `0x8F` set the law knows at once.
3. **The crime is too small.** With one crime of 50 points no car came in 72 s; with one of 200 points a SWAT van came within about 45 s.

`_SPOTTED` 1 means the player is seen; recognition is counted apart for the person, the looks and the car.

## Bases

`bases.py` lays boxes along the real fences, puts soldiers, Rhinos and jets there, and VI's own camera on poles. Stars come only when a camera or a soldier **sees** the player (`eyes.rs`).

## Seen in the game

Four stars with SWAT and six with soldiers, Rhino, APC and Patriots. Three stars, watched for 90 s in Los Santos: patrol cars after about 30 s, the police helicopter hovering 45 m away after about 40 s, then an officer arrested the player on foot, who was set free on the steps of the nearest station.

## The right patrol car

The lists of vehicles mark police cars in two ways: some entries name a build of their own, most only carry the tag `POLICE` (key `hash_CDAA76F1`). Changing the first kind alone let a sedan of 2019 through. `cars.py` changes both, 174 tagged entries: road cars become one patrol car, pickups VI's police pickup of 1995. VI has no police version of the '95 Impaler SZ: none of its entries carries the tag, and its one unnamed build turned out to be civil. The Stanier stands in.

A test place has to be above the ground. A player put a few metres under it swims below the map, and that looks like a hole in the collision.

## Four forces, four uniforms

A force is named by its faction in the area's part (`law.py`): 639CCD75 lies over Los Santos, E70641EC over San Fierro, 64FE886E over Las Venturas, 3C87DD45 over the country. VI's rules for the last three first ask only patrols that are near by already (request C67437C4), so with three stars nobody came. `stars.py` (`cities`) gives them the rules of the first one, with a copy of every rule that leads to a crew, so that each force wears its own uniform.

Checked with three stars: Las Venturas `lvpd1` after about 25 s, San Fierro `sfpd1` after about 15 s, the country `csher` and `dsher` after about 15 s.
