# Environments

The subject must stand somewhere believable. Before writing code, fill in this plan for each place:

| Layer | Question | Road | Space |
|---|---|---|---|
| near | what passes close to the camera? | kerb, grass, parked cycle | dust, a rock |
| middle | where does the subject stand? | road, vehicles, people | the planet, its moons |
| far | what closes the view? | houses, trees, wires, hills | galaxy band, coloured gas, many sizes of stars |
| light | time of day, direction, colour | low evening sun, street lamps | one hard sun, dark shadow side |
| life | what moves that is not the subject? | traffic, leaves, washing | drifting dust, turning planet |
| details | what proves someone looked closely? | signs, stains, paint lines | craters, ring gaps, cloud bands |

Ask what the viewer would find missing in a photo of that place, and add it. Choose the region and time the script implies.

## Ready pieces in `kit/env.py`  (`import env as ev`)
- `space(sun_from, sun_up, ...)`: galaxy band, coloured gas, stars, hard sun. Change `seed`, `glow`, `warm`, `amount` in every shot, otherwise all space looks the same. `sun_from`: negative = light from the left of the picture, near 0 = from the camera, near 180 = from behind the subject. If the Sun is in the picture, the lit side must face it.
- `dust` (gives speed and depth), `sun_surface`, `gas_giant` (bands, storm, `rings=True`), `asteroids`, `spark` (a followed packet of light). Rocky planets: `space.planet`.
- `terrace(light='night'|'dawn', wash=, things=)`: a south Indian flat roof with a neighbourhood around it. Good as the place where the viewer lives.
- `boulders` for rocks near the camera, `birds` for a living sky, `no_shadow(obj)` for a small moon that would print a black dot on a planet.

General pieces in `kit/mk.py`: `sky ground building tree palm power_line compound_wall room grass rocks puffs`. Streets, factories, villages, kitchens and other places are built from these for the video. Period places: `history.md`.

## Building a new place
1. One function per place, with parameters for time of day and seed, used by all its shots.
2. Start with the far layer and light, then the middle, then the near layer.
3. Repeat things in numbers, each slightly different in size, angle, colour. Use `merged`, `rocks` or `boxes` for hundreds.
4. At least two things move besides the camera.
5. Two kinds of light outdoors at night: cool sky and warm lamps. Lit windows at evening.
6. The subject stays the brightest or most colourful thing. Surroundings are quieter and may blur slightly with distance.
7. Nothing behind the subject in the same colour or brightness: a raised hand in front of washing on a line cannot be seen.

## Traps seen before
- `space.halo(obj, size)` starts where the object is and does not follow it. Parent it if the object moves.
- Things enlarged beyond their purpose look like toys: `k.rocks` close up are boxes. Look at the asset sheet.
- Random craters, clouds or stains can form a face. Look for it and change the seed.
- No sound travels in vacuum. Use soft interface sounds, not explosions.
