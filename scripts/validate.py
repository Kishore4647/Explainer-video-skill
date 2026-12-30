"""validate.py <project>  - checks storyboard, scene and originality notes before any rendering."""
import sys, ast; import common as c; c.ensure()
P = c.Project(sys.argv[1]).load(); E, Wn = [], []; sb = P.sb
src = (P.dir / 'scene.py').read_text(encoding='utf8') if (P.dir / 'scene.py').exists() else ''
try: fns = {n.name for n in ast.parse(src).body if isinstance(n, ast.FunctionDef)}
except SyntaxError as e: E.append(f'scene.py syntax error line {e.lineno}: {e.msg}'); fns = set()
ids = [s['id'] for s in P.shots + P.insets]
for d in {i for i in ids if ids.count(i) > 1}: E.append(f'shot id "{d}" is used twice')
for i in ids:
    if not i.isidentifier(): E.append(f'shot id "{i}" must be letters/digits/underscore, not starting with a digit')
    if fns and 'shot_' + i not in fns: E.append(f'scene.py has no function shot_{i}(k, S)')
for s in P.shots:
    d = s['end'] - s['start']
    if d < .5: E.append(f'shot {s["id"]} lasts {d:.2f}s (min 0.5): times out of order?')
    elif d > (9 if P.form == 'long' else 6): Wn.append(f'shot {s["id"]} lasts {d:.1f}s; the style averages about 2s. Split it or put several events inside')
    if not s.get('shows'): E.append(f'shot {s["id"]} needs "shows": what the viewer sees and why it proves the spoken line')
avg = P.dur / len(P.shots)
if avg > (4.8 if P.form == 'long' else 3.6): Wn.append(f'average shot {avg:.1f}s; aim for {"3-4.5" if P.form == "long" else "2.0-2.9"}s')
if P.shots[0]['end'] > 4: Wn.append('first cut comes after 4s; the hook needs movement earlier')
if P.form:                                                              # projects of the long-explainer-video skill
    PL = sb.get('places', {}); used = {s.get('place') for s in P.shots}
    for n, q in PL.items():
        for k in ('near', 'middle', 'far', 'light', 'life', 'details'):
            if not str(q.get(k, '')).strip(): E.append(f'places.{n}.{k} is empty (write "none, because ..." if it is left out on purpose)')
    for s in P.shots:
        if s.get('place') not in PL: E.append(f'shot {s["id"]}: place "{s.get("place")}" is not described in places')
        if not s.get('beats'): E.append(f'shot {s["id"]} needs beats: what must be seen on which word')
        for b in s.get('beats', []):
            t = P.t(b['at'])
            if not s['start'] - .3 <= t <= s['end'] + .05: E.append(f'shot {s["id"]}: beat at {b["at"]} ({t:.2f}s) is outside the shot ({s["start"]:.2f}-{s["end"]:.2f}s)')
            if not ('text' in b or 'part' in b) or 'part' in b and b.get('does', 'inview') not in ('inview', 'appears', 'moves', 'turns'): E.append(f'shot {s["id"]}: a beat needs "text", or "part" with does = inview, appears, moves or turns')
    if len(PL) < 2 and P.dur > 40: Wn.append('only one place in the whole video: viewers tire of it')
    said = [w for w in P.words if not any(s['start'] <= w['s'] < s['end'] for s in P.shots)]
    if said: E.append(f'{len(said)} spoken words have no shot')
    for s in P.shots[1:]:
        w = next((w for w in P.words if w['s'] + .1 < s['start'] < w['e'] - .1), None)
        if w: Wn.append(f'the cut to {s["id"]} falls in the middle of the word "{w["w"]}" (w{w["i"]})')
    ch = sb.get('chapters', [])
    if P.form == 'long' and P.dur > 90:
        T_ = [P.t(x['at']) for x in ch]
        if len(ch) < 3 or T_[0] > .01 or any(b - a < 10 for a, b in zip(T_, T_[1:] + [P.dur])): E.append('chapters: YouTube needs at least 3, the first at 0, each 10 s or longer')
o = sb.get('originality', {})
for k in ('hook_type', 'structure', 'setting', 'palette', 'analogy', 'closing', 'whats_new', 'human_input'):
    if not str(o.get(k, '')).strip(): E.append(f'originality.{k} is empty')
F = sb.get('facts', [])
if len(F) < 2: E.append('facts: list the technical claims in the script with a source each (at least 2)')
for f in F:
    if not f.get('source'): E.append(f'fact without source: {f.get("claim")}')
B = P.brand
if not B.get('channel_name'): E.append("brand.json: channel_name is empty (use the user's own channel)")
if B.get('voice') not in ('own', 'own_clone', 'hired', 'ai'): E.append('brand.json: voice must be own, own_clone, hired or ai (ask the user)')
if B.get('logo') and not (P.dir / B['logo']).exists(): E.append('brand.json: logo file missing')
from sfx import NAMES
for x in sb.get('sfx', []):
    P.t(x['at'])
    if x['name'] not in NAMES: E.append(f'sfx "{x["name"]}" unknown; use {sorted(NAMES)}')
from overlay import Builder
Wn += Builder(P, 'preview').build().problems
print(f'{len(P.shots)} shots, average {avg:.2f}s, video {P.dur:.2f}s')
for e in E: print('ERROR', e)
for w in Wn: print('WARN ', w)
print('INVALID' if E else 'VALID'); sys.exit(1 if E else 0)
