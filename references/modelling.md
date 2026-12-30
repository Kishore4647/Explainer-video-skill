# Writing scene.py

Every shot is rendered in a fresh, empty Blender file: build everything the shot needs inside `shot_<id>(k, S)` by calling your own set and part functions. `k` is the kit (`kit/mk.py`), `S` the shot.

`S.dur` length in seconds. `S.w(12)` when word 12 starts, `S.w(12, True)` when it ends, both relative to the shot start. All kit times are relative to the shot start too, may be negative, and motion should be tied to `S.w`, not to guessed numbers.

```python
"""<topic>. Hero: ... Set: ..."""
import math, random
def yard(k):            # set
    k.sky('day', sun_from=-40); k.ground(k.soil()); ...
def pump(k, cut=False): # hero part, real proportions in metres
    body = k.lathe([(0,0),(.10,0),(.10,.3),(.12,.3),(.12,.32),(.09,.32),(.09,.01),(0,.01)], m=k.paint('#2f6fb0'))
    if cut: body = k.cutaway(body, (.5,.3,.8), (0,-.15,.2))[0]
    return body
def shot_inside(k, S):
    yard(k); pump(k, cut=True)
    k.flow([(0,0,.02),(0,0,.3)], 20, .8, .006)
    k.anchor('piston', None, (0,-.01,.15))
    k.camera([(0,(.3,-1.2,.5),(0,0,.2),55), (S.dur,(0,-.8,.3),(0,0,.18),55)])
```

## Kit map (signatures in kit/mk.py)
- **Materials**: `paint metal plastic rubber cloth plaster concrete soil asphalt wood skin glass water tiles glow mat`; heat with `key_color`, light up with `key_glow`.
- **Shapes**: `box boxes cyl tube ring ball lathe extrude gear spring sweep loft bolts text3d arrow3d`. `lathe` (profile turned on an axis) makes most machine parts. `boxes`, `bolts`, `merged` put many details in one object.
- **Assemble**: `group(name, objs, origin)`, then move or turn the group. `cutaway(objs, size, loc, color)` before grouping. `xray(objs, t0, t1)`.
- **Move**: `move come_from turn spin pop show shake key`; eases `smooth linear back bounce expo const`. `on_frame(fn)` for anything procedural.
- **Substances**: `flow` (dots on a path), `puffs` (steam, smoke, dust), `rocks scatter grass`.
- **Sets**: `sky ground room compound_wall building tree palm power_line lamp`.
- **People**: `p = k.Person(loc, face, shirt=, lower=, style='lungi'|'pants'|'shorts'|'skirt'|'saree')`. Vary them with `skin_c`, `build` (.85-1.25), `scale`, `hair_style` (short, bun, long, bald), `moustache`, `cap`, `towel`, `check` (second shirt colour), `hands` (relaxed, grip, point, flat). `Person.meshes` can be passed to `show` or `xray`.
  Acting: `p.pose(t, spine=(12,0,0), hipL=(-20,0,0), knL=(25,0,0))`, `p.reach(t,'R',(x,y,z))` puts the palm on a point, `p.look(t, point)`, `p.walk(t0, t1, to)`.
- **Topic packs**: `import space as sp` (see space.md), `import history as hs` (see history.md: period people, crowds, animals, masonry, ships). `import env as ev` (surroundings: rich space, dawn or night roof with a neighbourhood, asteroids, natural `boulders`, `birds`). Useful outside their topic too.
- **Camera**: `camera([(t, pos, look, lens)], fstop=None)`, `whip`. Exactly one `camera` call per shot; call `whip` after it.

## What makes it look good
1. Real proportions. Write the dimensions in comments first.
2. Closed, thick shapes. A shell needs an outer and an inner profile, or the section face cannot fill.
3. Bevels, a rim, a seam, bolts, a second material. A bare cylinder looks like a placeholder.
4. Contact: compute z positions so parts rest on each other.
5. Show rotation with a stripe, spokes or bolts.
6. Light: outdoors `sky` is enough. Indoors add 2 or 3 `lamp`s: warm key, cool rim. Energy grows with distance squared: about 10-20 W at 1 m for tabletop sets, 100-300 W for rooms.
7. Separate the hero from the background by colour and by brightness.
8. People are stylised, best from the waist up or full length, busy with something. Lean the spine, bend the knees and use `look`, so nobody stands like a doll. Avoid face close-ups. Each adds about 2 s of set-up per shot; use up to about six.

## Traps
- `ground()` and `room()` both sit at z=0 and flicker if combined; use one, or `ground(z=-.12)`. The ground casts no shadow; pass `casts=True` if sunlight must not reach a space below it.
- `cutaway` returns new objects; keep the return value. Handles and small parts are better left uncut and moved slightly back.
- `shake` and `flow` set `location` every frame, so wrap an object in `group` before also keying it.
- `glow` above strength 2 burns out to white.
- `text3d` is for Latin letters and digits only. Tamil and other Indic text belongs in overlays, or on a sign as short Latin text.
- Do not put real company names or logos on objects.
- For thousands of pieces use `rocks` or `merged`, not a loop of `ball`.
- Tiny subjects (under 5 cm) work at true size; the camera clips at 5 mm.
