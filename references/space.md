# Space pack (`kit/space.py`)

In scene.py: `import space as sp`, next to the normal kit `k`. Call `sp.deep_space()` or `k.sky()` **first** in the shot, because Earth's city lights read the sun direction.

| Need | Call |
|---|---|
| black sky, stars, hard sun | `deep_space(sun_from=-60, sun_up=12, milky=.5, fill=.05)` |
| planets | `planet('earth', r, loc, face_lon=78, spin=.02)`; also moon mars mercury venus jupiter saturn uranus neptune rock |
| star, glow | `sun_star(r, light=...)`, `halo(obj, size, color)` |
| orbits | `orbit_line(a, e, incl=, dashed=)`, `in_orbit(obj, period, a, e, centre)` with the **same** a, e, incl, turn |
| gravity, eclipse | `gravity_grid(depth, centre=)`, `cone_shadow(p0, r0, p1, r1)` |
| rocket | `g = rocket(h, r, cut=True)`; move `g['stage1']`, `g['inter']`, `g['stage2']`, `g['fairL']`, `g['fairR']`, `g['payload']` or `g['all']` |
| engines | `nozzle`, `flame(r, length, t0, t1, vacuum=True, parent=, loc=)` |
| craft | `satellite`, `capsule`, `plasma(cap, s)` for re-entry, `launch_tower` |
| on the ground | `surface('moon'|'mars')`, `astronaut(loc, face)` (same pose/reach/walk as Person) |
| black hole | `black_hole(r)` |

## Say what is real and what is not
- Earth and Moon use NASA maps. **Credit "Imagery: NASA" in the description.** Never show NASA's or ISRO's logo, or imply they approve the video, unless there is written permission.
- Mars and the other planets are stylised: do not point at a named place on them.
- Sizes and distances are almost never to scale on screen. Put a small label, "not to scale" in the script's language, on the first such shot.
- The gravity sheet is an analogy; the black hole is an artist's view. Say so when it matters.
- The rocket is generic. When the script is about a real vehicle, change stages, engine count and boosters to match it, and check a source.
- Real mission scenes that look real need the AI-use disclosure. Stylised explanation normally does not.

## Physics viewers will check
- No sound in a vacuum: keep `engine` and `whoosh` for shots with air, or as quiet interface sounds.
- No blowing smoke or flickering dust clouds in a vacuum; use `flame(vacuum=True)`, wide and faint. Dust falls straight down on the Moon.
- Orbiting things are falling, not beyond gravity. Speed is highest at the closest point; `in_orbit` does this.
- Planets turn anticlockwise seen from the north and orbit the same way; Venus turns backwards, Uranus lies on its side.
- The night side is really dark and the lit side always faces the sun. Keep one sun direction through a scene.
- A capsule enters blunt side first. Most of the heat comes from squeezed air, not from friction.
- The Moon always shows Earth the same face: `in_orbit(moon, ..., face=True)`.

- A satellite goes dark inside a planet's shadow. That is correct; if the shot is not about it, start `phase` elsewhere or move `sun_from`.

## Ideas that keep space videos from looking alike
Set scenes on the ground too: a school terrace, a launch pad, inside the tank, on a table with fruit as planets, a stone whirled on a string. A black sky in every shot is the quickest way to look templated.
