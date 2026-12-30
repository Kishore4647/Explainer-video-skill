"""render.py <project> [--assets | --preview | --draft] [--shots a,b] [--workers 2] [--quality standard|high]
--preview renders 3 stills per shot at half size and writes build/preview_sheets/. --draft renders small pictures, 10 a second, for assemble.py --draft and motion.py --draft. Final renders resume: finished, unchanged shots are skipped."""
import argparse, ast, hashlib, json, os, subprocess, sys, time, threading; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import common as c; c.ensure()
p = argparse.ArgumentParser(); p.add_argument('project'); p.add_argument('--preview', action='store_true'); p.add_argument('--draft', action='store_true'); p.add_argument('--assets', action='store_true', help='each asset_<name>(k) of scene.py from four sides and close up'); p.add_argument('--shots'); p.add_argument('--workers', type=int, default=2); p.add_argument('--quality', choices=['standard', 'high'], default='standard')   # standard: 3D at 2/3 size, upscaled; text is always full size
p.add_argument('--max-temp', type=int, default=86, help='pause when the NVIDIA card reaches this many C; 0 = off'); p.add_argument('--samples', type=int); a = p.parse_args()
if a.preview + a.draft + a.assets > 1: c.die('choose one of --assets --preview --draft')
P = c.Project(a.project).load(); bl, _ = c.find_blender()
if not bl: c.die('Blender 4.2+ not found; run doctor.py')
src = (P.dir / 'scene.py').read_text(encoding='utf8'); T = ast.parse(src)
shared = '\n'.join(ast.unparse(n) for n in T.body if not (isinstance(n, ast.FunctionDef) and n.name.startswith(('shot_', 'asset_')))); own = {n.name[5:]: ast.unparse(n) for n in T.body if isinstance(n, ast.FunctionDef) and n.name.startswith('shot_')}
kit = (c.SKILL / 'kit/mk.py').read_text(encoding='utf8') + 'driver-1' + ''.join((c.SKILL / f'kit/{n}.py').read_text(encoding='utf8') for n in ('space', 'history', 'env') if n in src)   # raise the number when a driver change alters pictures
samples = a.samples or (4 if a.draft else 10 if a.preview or a.assets or a.quality == 'standard' else 20); sub = 'assets' if a.assets else 'preview' if a.preview else 'draft' if a.draft else 'frames'; want = a.shots.split(',') if a.shots else None; todo = []
allS = [(s, P.size) for s in P.shots] + [(s, [round(min(P.size)*.5)]*2) for s in P.insets]
if a.assets:
    own = {n.name[6:]: ast.unparse(n) for n in T.body if isinstance(n, ast.FunctionDef) and n.name.startswith('asset_')}; allS = [({'id': n, 'f0': 0, 'f1': 5, 'start': 0, 'end': 5 / P.fps}, [1920, 1440]) for n in own]
    if not own: c.die('scene.py has no asset_<name>(k) functions')
    import shutil; [shutil.rmtree(d) for d in (P.build / 'assets').glob('*') if d.name not in own]                     # assets since removed from scene.py
key = lambda i, s: hashlib.sha1(json.dumps([shared, own[i], kit, s['f0'], s['f1'], P.words if not a.assets else 0], ensure_ascii=False).encode()).hexdigest()[:16]      # what review.py signs: content, not size
if P.form and not (a.assets or a.preview or a.draft):
    import review; gone = review.missing(P, {s['id']: key(s['id'], s) for s in P.shots if s['id'] in own and (not want or s['id'] in want)})
    if gone: c.die('no final render before the audience review. Run review.py, look, fix, and fill in build/review/review.json for: ' + ', '.join(gone))
for w in want or []:
    if w not in [s['id'] for s, _ in allS]: c.die(f'no shot "{w}"')
for s, size in allS:
    if want and s['id'] not in want: continue
    if s['id'] not in own: c.die(f'scene.py has no shot_{s["id"]}')
    n = s['f1'] - s['f0']; z = [2*round(v/4) for v in size] if a.preview or a.assets else [2*round(v/6) for v in size] if a.draft else size if a.quality == 'high' else [2*round(v/3) for v in size]
    fr = sorted({max(1, round(n*.08)), max(1, round(n*.36)), max(1, round(n*.65)), max(1, round(n*.94))} if P.form else {max(1, round(n*.08)), round(n*.5) or 1, max(1, round(n*.94))}) if a.preview else [1, 2, 3, 4, 5] if a.assets else c.draft_frames(n) if a.draft else list(range(1, n + 1))
    h = hashlib.sha1(json.dumps([shared, own[s['id']], kit, z, samples, s['f0'], s['f1'], P.fps, fr[-1], P.words], ensure_ascii=False).encode()).hexdigest(); out = P.build / sub / s['id']
    if (out / 'done.txt').exists() and (out / 'done.txt').read_text() == h and all((out / f'{f:05d}.jpg').exists() for f in fr): continue
    if out.exists():
        for f in [*out.glob('*.jpg'), out / 'done.txt']: f.unlink(missing_ok=True)
    todo.append({'id': s['id'], 'start': s['start'], 'end': s['end'], 'size': z, 'frames': fr, 'out': str(out), 'hash': h, 'track': 0 if a.preview or a.assets else n, 'asset': a.assets, 'key': key(s['id'], s)})
tot = sum(len(x['frames']) for x in todo); print(f'{len(todo)} shots to render, {tot} frames', flush=True); t0 = time.time(); failed = []; lk = threading.Lock(); done = [0]
def go(d, retry=True):
    j = P.build / f'job_{d["id"]}.json'; c.wr(j, {'project': str(P.dir), 'pause': str(P.build / 'pause'), 'fps': P.fps, 'font': str(c.FONT), 'samples': samples, 'blur': True, 'words': P.words, 'shots': [d]})
    r = subprocess.run([bl, '-b', '--factory-startup', '-noaudio', '-P', str(c.SKILL / 'kit/driver.py'), '--', str(j)], capture_output=True, text=True, encoding='utf8', errors='replace'); j.unlink(missing_ok=True); L = r.stdout + r.stderr
    good = f'SHOT_OK {d["id"]}' in L
    if not good and 'SHOT_FAIL' not in L and retry: return go(d, False)      # Blender itself crashed: once more
    with lk:
        for l in L.splitlines():
            if l.startswith('WARN'): print(f'  [{d["id"]}] {l}')
        if good: done[0] += len(d['frames']); el = time.time() - t0; print(f'ok   {d["id"]:<18} {done[0]}/{tot} frames, about {el/done[0]*(tot-done[0])/60:.1f} min left', flush=True)
        else: failed.append(d['id']); print(f'FAIL {d["id"]}\n' + (L[L.find('SHOT_FAIL'):] if 'SHOT_FAIL' in L else L[-1500:]), flush=True)
PAUSE = P.build / 'pause'; PAUSE.unlink(missing_ok=True); stop = threading.Event(); heat = {'peak': 0, 'paused': 0., 'warned': False}
def temp():
    try: return max(int(x) for x in subprocess.run(['nvidia-smi', '--query-gpu=temperature.gpu', '--format=csv,noheader'], capture_output=True, text=True, timeout=10).stdout.split())
    except Exception: return None                                       # not NVIDIA: no guard possible
def guard():
    while not stop.wait(2):
        t = temp()
        if t is None: return
        heat['peak'] = max(heat['peak'], t)
        if PAUSE.exists():
            heat['paused'] += 2
            if t <= a.max_temp - 10: PAUSE.unlink(missing_ok=True)
        elif t >= a.max_temp:
            PAUSE.write_text('cooling')
            if not heat['warned']: heat['warned'] = True; print(f'  graphics card at {t} C: pausing to cool whenever it gets this hot (limit --max-temp {a.max_temp})', flush=True)
if a.max_temp and todo: threading.Thread(target=guard, daemon=True).start()
try:
    with ThreadPoolExecutor(a.workers) as ex: list(ex.map(go, todo))
finally: stop.set(); PAUSE.unlink(missing_ok=True)
if heat['paused']: print(f"cooling pauses: {heat['paused']/60:.1f} min, peak {heat['peak']} C. If this happens often, clean the card's fan and heatsink.")
if failed: c.die('failed shots: ' + ', '.join(failed))
print(f'rendered in {(time.time()-t0)/60:.1f} min')
if a.preview:
    import sheet; sheet.preview(P, want)
if a.assets:
    import sheet; sheet.assets(P)
