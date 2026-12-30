"""Plants known movement faults and checks that motion.py finds each one, and nothing in the clean shots. python motion_test.py <outdir>"""
import sys, json, subprocess, re; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts')); import common as c; c.ensure()
D = Path(sys.argv[1]).resolve() / 'motion-test'; (D / 'build').mkdir(parents=True, exist_ok=True)
SETS = {'clean': None, 'walk': None, 'jump': 'jump', 'flash': 'flash', 'flicker': 'flicker', 'frozen': 'frozen', 'glide': 'glide', 'snap': 'snap', 'camera': 'jump'}
(D / 'scene.py').write_text('''
def base(k, cam=None):
    k.sky('day'); k.ground(k.soil()); k.camera([(0, (0, -6, 1.8), (0, 0, 1), 40), (1.6, cam or (.5, -5.6, 1.8), (0, 0, 1), 40)])
def crate(k, x=0): return k.box((.8, .8, .8), (x, 0, .4), k.wood())
def shot_clean(k, S):
    base(k); o = crate(k, -1); k.come_from(o, .2, .7, (0, 0, 3)); w = k.group('w', [k.gear(.4, 12, .1, (1, 0, .8), k.metal())], (1, 0, .8)); k.spin(w, 'Y', .5); k.flow([(-1, -.6, 1.6), (1, -.6, 1.6)], 12, .6, .03); k.puffs((0, 0, .8), n=10)
def shot_walk(k, S): base(k); k.Person((-1, 0, 0), face=90).walk(0, 1.6, (.8, 0, 0))
def shot_jump(k, S): base(k); o = crate(k); k.key(o, 'location', [(0, (-.5, 0, .4)), (.8, (.5, 0, .4))], 'const')
def shot_flash(k, S): base(k); crate(k, -1); o = crate(k, .6); k.show(o, .8, .867)
def shot_flicker(k, S):
    base(k); k.box((2, .02, 1.6), (0, 0, .9), k.paint('#d02020'), 0); k.box((2, .02, 1.6), (0, 0, .9), k.paint('#f0f0f0'), 0)
    o = k.box((1.6, .02, 1.2), (0, -.05, .9), k.paint('#101010'), 0); k.on_frame(lambda t: setattr(o, 'hide_render', round(t*30) % 2 == 0))
def shot_frozen(k, S): k.sky('day'); k.ground(k.soil()); crate(k); k.camera([(0, (0, -6, 1.8), (0, 0, 1), 40), (1.6, (0, -6, 1.8), (0, 0, 1), 40)])
def shot_glide(k, S): base(k); p = k.Person((-1, 0, 0), face=90); k.move(p.root, 0, 1.6, (1.6, 0, 0), 'linear')
def shot_snap(k, S): base(k); p = k.Person((0, 0, 0)); p.pose(.7, shR=(0, 0, 0)); p.pose(.77, shR=(-170, 0, 0))
def shot_camera(k, S): k.sky('day'); k.ground(k.soil()); crate(k); k.camera([(0, (0, -6, 1.8), (0, 0, 1), 40), (.8, (3, -5, 2.5), (0, 0, .5), 40)], ease='const')
''', encoding='utf8')
L = 1.6; n = len(SETS); c.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'sine=300:duration={n*L}', D / 'audio.wav'])
c.wr(D / 'build/words.json', {'duration': n*L, 'words': [{'w': 'a', 's': i*L, 'e': i*L + .5} for i in range(n)]}); c.wr(D / 'brand.json', {'channel_name': 'Test'})
c.wr(D / 'storyboard.json', {'title': 't', 'fps': 30, 'size': [1080, 1920], 'shots': [{'id': s, 'start': i*L, 'shows': s} for i, s in enumerate(SETS)], 'overlays': [{'type': 'label', 'text': 'Test', 'at': .2, 'until': 1.2, 'pos': [.5, .2]}]})
R = lambda s, *a: subprocess.run([sys.executable, str(c.SKILL / 'scripts' / s), str(D), *a], capture_output=True, text=True, encoding='utf8')
bad = 0
for step in ('render.py', 'motion.py', 'assemble.py'):
    r = R(step, '--draft', *(['--workers', '3'] if step == 'render.py' else [])); print(r.stdout[-300:] if step != 'motion.py' else r.stdout)
    if r.returncode: print(r.stderr[-1500:]); sys.exit('MOTION_TEST FAILED at ' + step)
    if step == 'motion.py':
        got = {}; [got.setdefault(m[0], set()).add(m[1]) for m in re.findall(r'^CHECK (\w+)\s+[\d.]+s\s+(\w+)', r.stdout, re.M)]
        for s, want in SETS.items():
            ok = want in got.get(s, ()) if want else not got.get(s); bad += not ok; print(('OK    ' if ok else 'WRONG ') + f'{s}: wanted {want or "nothing"}, found {sorted(got.get(s, [])) or "nothing"}')
print('MOTION_TEST', 'FAILED' if bad else 'OK'); sys.exit(bool(bad))
