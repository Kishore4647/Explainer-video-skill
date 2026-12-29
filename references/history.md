# History pack (`kit/history.py`)

In scene.py: `import history as hs`, next to the normal kit `k`. Metres, fronts face -Y. Set `k.sky()` first.

| Need | Call |
|---|---|
| real block walls | `c = hs.masonry(w, h, d, loc, course, kind=, holes=[(x0,z0,x1,z1)])` returns courses; `hs.build_up(c, t0, t1)` lays them one by one, or `k.group('wall', c)` |
| fort | `fort_wall(x0, x1, y, h, thick, section=True)` (rubble core at the x1 end), `bastion`, `fort_gate()` with `doorL`, `doorR` |
| temple | `gopuram(h, tiers=, style='painted' or 'stone', colors={...})`, `vimana(h, tiers=)`, `pillar`, `hall(nx, ny)` with `plinth pillars beams slabs`. `parts=True` on the towers returns pieces for `build_up` |
| stone kinds | granite sandstone red laterite lime brick mud timber, or a pair of colours; `stone(kind, moss)` |
| moving stone | `on_rollers(size, start, to, t0, t1)`, `ramp`, `shear_legs()` then `h['lift'](t0, t1, dz)`, `scaffold`, `rope(a, b)` (follows objects, `p.j['wrR']`, `e['hitch']`) |
| ship | `g = ship(L, W, rig='lateen' or 'square', masts=, cut=True)`, `cut_sea(g)` for a sliced view, `sea()` + `bob(g['all'])` otherwise, `sewn_planks(t0=, t1=)` |
| weapons | `cannon(cut=True)`, `fire(g, t)`, `trebuchet()` then `g['throw'](t)`, `sword spear bow shield`; `give(person, 'R', prop)`, `carry_shield` |
| people | `person('king'|'queen'|'soldier'|'archer'|'guard'|'mason'|'sailor'|'merchant'|'villager', loc, face, color=, lower=)`: a normal `Person`, so `pose reach look walk` work. Build others with `bare armlets bangles necklace sash cuirass helmet turban crown` |
| many people | `crowd(ranks(7, 8), [dict(role='soldier'), dict(role='soldier', color=..)], 'march')`; also `cheer`, `idle`; `beat=False` for a loose crowd |
| animals | `elephant horse bullock` with `to=(x,y,z)` to walk; `ride(person, horse)`, `ride(person, elephant, 'neck')`; riders need `style='pants'` or `'shorts'` |
| light, colour | `torch`, `flag` |

Cost: each dressed person adds about 4 s of set-up per shot, a crowd look about 8 s; crowd size is almost free (tested with 56). Show faces small; tell emotion through body, light and pace. Animal steps match the speed set by `to`; keep it natural: elephant up to 1.2 m/s, horse 1.6, bullock 1. A `WARN` says when it is too fast.
Red or laterite stone under the `golden` sky turns the whole frame orange: use `day` or `morning`, or a contrasting colour for the subject.

## The parts are generic: make them match the subject
- Look up the real building first: height, base, number of storeys, stone, colour, period. Pass those numbers. Where sources disagree, use the script's figure and tell the user.
- Never present the generic tower, crown or ship as an exact copy of a named one. If its real look is unknown, add a small label such as "artist's view" in the script's language.
- Change `colors`, `tiers`, `kind`, sky and camera in every video. The same painted tower in each video looks templated.
- Tower figures are neutral shapes. Do not name them as deities. Treat every religion's buildings and symbols with the same care; no jokes, no damage shown for effect.

## Mistakes viewers will catch
- **Vimana and gopuram differ.** The vimana stands over the shrine; the gopuram is the gateway. In early Chola temples the vimana is the tallest part; the giant painted gateways are mostly later.
- Popular stories are not proof. Examples: the kilometres-long ramp for the Thanjavur capstone, its "80 tonnes" and "single stone", temples "without shadow". Say "it is believed" or "one theory", or ask the user for a source.
- No complete Chola ship has been found, so any full ship is a reconstruction. Sewn planking in the Indian Ocean is well documented.
- Check dates: no cannon in Indian scenes before gunpowder artillery arrived (rare before the 1400s, common in the 1500s); no chilli, potato, tomato, maize or tobacco before the Portuguese; no glass windows, electric poles or modern buildings in the background.
- Crowns, flags and armour changed over centuries. Use plain flags unless a real emblem is confirmed.
- Rollers move at half the speed of the load and somebody carries the freed logs to the front. `on_rollers` does the speed; mention or show the people.
- A counterweight thrower needs the heavy box on the short arm. A gun rolls back when it fires.

## Policy
- Battles: no blood, bodies or suffering, and no praise of violence. Show formation, tactics and engineering. Graphic war scenes limit ads.
- Weapons: explain the principle and the history. Never give recipes, mixtures, dimensions or steps for making a working gun, rocket or explosive, even if the script does; tell the user why.
- Do not take sides between communities, dynasties or languages. Flag any sentence that demeans a group.
- Realistic-looking scenes of real events or people need the AI-use disclosure. Stylised reconstruction normally does not; when unsure, disclose.
- Do not copy frames from films, serials or museum photos.

## Ways to vary history videos
Build it course by course / open one wall and look at the core / follow one stone from quarry to top / two designs attacked by the same weapon / a mason's day / start from the ruin and rebuild it.
