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
    elif d > 6: Wn.append(f'shot {s["id"]} lasts {d:.1f}s; the style averages about 2s. Split it or put several events inside')
    if not s.get('shows'): E.append(f'shot {s["id"]} needs "shows": what the viewer sees and why it proves the spoken line')
avg = P.dur / len(P.shots)
if avg > 3.6: Wn.append(f'average shot {avg:.1f}s; reference pace is 2.0-2.9s')
if P.shots[0]['end'] > 4: Wn.append('first cut comes after 4s; the hook needs movement earlier')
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
