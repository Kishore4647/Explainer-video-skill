"""motion.py <project> [--draft] [--shots a,b]  - movement check. Finds sudden jumps, flashes, flicker, frozen pictures, gliding people and
limbs that snap, and writes strips of frames in a row to build/motion_sheets/. Reads build/draft with --draft, else build/frames."""
import argparse, json, sys; import common as c; c.ensure()
import numpy as np; from pathlib import Path; from PIL import Image, ImageDraw, ImageFont; from concurrent.futures import ThreadPoolExecutor
p = argparse.ArgumentParser(); p.add_argument('project'); p.add_argument('--draft', action='store_true'); p.add_argument('--shots'); a = p.parse_args()
P = c.Project(a.project).load(); F = P.build / ('draft' if a.draft else 'frames'); want = a.shots.split(',') if a.shots else None; TW, TH = 20, 20
S = [s for s in P.shots + P.insets if not want or s['id'] in want]; out = P.build / 'motion_sheets'; out.mkdir(exist_ok=True); [x.unlink() for x in out.glob('*.jpg')]
if not S: c.die('no such shot')

def merge(E, gap=6):
    """Events of one kind close together become one. E: (frame, kind, text, box)"""
    R = []
    for e in sorted(E, key=lambda e: (e[1], e[0])):
        if R and R[-1][1] == e[1] and e[0] - R[-1][4] <= gap: R[-1][4] = e[0]; R[-1][5].add(e[2])
        else: R.append([*e, e[0], {e[2]}])
    return [(r[0], r[1], sorted(r[5])[0] + (f' (and {len(r[5])-1} more)' if len(r[5]) > 1 else ''), r[3]) for r in R]

def scene_check(s, d):
    """From recorded 3D positions: every frame, also those a draft did not draw."""
    z = np.load(d / 'motion.npz'); A, kind, who, cam = z['a'].astype('f8'), z['kind'], z['who'], z['cam'].astype('f8'); n = len(A); E = []
    if n < 5: return E
    def lonely(v):                                                         # a step far bigger than the ones before and after it
        q = np.pad(v, (1, 1)) if v.ndim == 1 else np.pad(v, ((1, 1), (0, 0))); return v > 4 * np.maximum(q[:-2], q[2:]) + 1e-9
    cp, cl = cam[:, :3], cam[:, 3:6]; ang = np.degrees(np.arccos(np.clip((cl[1:] * cl[:-1]).sum(1), -1, 1))); mv = np.linalg.norm(np.diff(cp, axis=0), axis=1)
    for f in np.nonzero(lonely(ang) & (ang > 2.5))[0]: E.append((f + 2, 'jump', f'the camera turns {ang[f]:.0f} degrees in one frame', None))
    for f in np.nonzero(lonely(mv) & (mv > .3 * np.median(mv) + .15))[0]: E.append((f + 2, 'jump', f'the camera moves {mv[f]:.1f} m in one frame', None))
    if not A.shape[1]: return merge(E)
    X, xy, k, size, vis = A[:, :, :3], A[:, :, 3:5], A[:, :, 5], A[:, :, 6], A[:, :, 7] > 0; asp = P.size[0] / P.size[1] if s in P.shots else 1.
    on = vis & (np.abs(xy[:, :, 0]) < asp/2 + size*.5) & (np.abs(xy[:, :, 1]) < .5 + size*.5); joint = kind != 'part'; loops = np.array([w.split('.')[0] in ('flow', 'puff') for w in who])      # particles restart by design
    step = np.linalg.norm(np.diff(X, axis=0), axis=2); scr = step * k[1:]; seen = on[1:] & vis[:-1] | on[:-1] & vis[1:]
    box = lambda f, i: (xy[f, i, 0]/asp + .5, .5 - xy[f, i, 1], max(.04, size[f, i]))
    hit = seen & lonely(scr) & (scr > .025) & (joint | (size[1:] > .012)) & ~loops; many = hit.sum(0)
    for f, i in zip(*np.nonzero(hit)):
        if many[i] > 3 and size[f+1, i] < .05: continue                    # small parts that loop, such as flow particles
        E.append((f + 2, 'jump', f'{"a person" if joint[i] else "part " + who[i]} jumps {step[f, i]:.2f} m in one frame', box(f + 1, i)))
    for i in np.nonzero(~joint & ~loops)[0]:                                        # shown or hidden for only 1 to 3 frames
        t = np.nonzero(np.diff(vis[:, i].astype(int)))[0] + 1
        for x, y in zip(t, t[1:]):
            if y - x <= 3 and size[x, i] > .012 and on[max(0, x-1):y+1, i].any(): E.append((x + 1, 'flash', f'part {who[i]} {"appears" if vis[x, i] else "vanishes"} for {y-x} frame{"s" if y - x > 1 else ""}', box(x, i)))
    R = {w: i for i, w in enumerate(who) if kind[i] in ('root', 'ride')}
    for w, r in R.items():
        J = {kind[i]: i for i in np.nonzero(who == w)[0] if joint[i]}; v = np.linalg.norm(np.diff(X[:, r, :2], axis=0), axis=1) * P.fps
        if kind[r] == 'root' and 'knL' in J:                               # moves over the ground while the knees do not
            go = (v > .3) & on[1:, r]; m = int(.5 * P.fps); runs = np.convolve(go, np.ones(m), 'valid') == m if len(go) >= m else np.zeros(1, bool)
            for f in np.nonzero(runs)[0]:
                kz = X[f:f+m+1, J['knL'], 2] - X[f:f+m+1, r, 2]; kr = X[f:f+m+1, J['knR'], 2] - X[f:f+m+1, r, 2]
                if np.ptp(kz) < .006 and np.ptp(kr) < .006: E.append((f + 1, 'glide', f'a person slides at {v[f]:.1f} m/s without taking steps', box(f, r))); break
        for q in ('wrL', 'wrR', 'neck'):
            if q in J:
                u = np.linalg.norm(np.diff(X[:, J[q]] - X[:, r], axis=0), axis=1); lim = .36 if q != 'neck' else .12
                for f in np.nonzero((u > lim) & on[1:, J[q]])[0][:1]: E.append((f + 2, 'snap', f'a {"hand" if q != "neck" else "head"} moves {u[f]*P.fps:.0f} m/s, too fast for a person', box(f + 1, J[q])))
    return merge(E)

def moving(s, d):
    """cover(f, x, y, slow): is a moving or appearing thing at that place around frame f? Then a change in the picture is expected."""
    if not (d / 'motion.npz').exists(): return lambda *q: False
    z = np.load(d / 'motion.npz'); A = z['a'].astype('f8'); asp = P.size[0] / P.size[1] if s in P.shots else 1.; loop = np.array([w.split('.')[0] in ('flow', 'puff') for w in z['who']], bool)
    if len(A) < 2 or not A.shape[1]: return lambda *q: False
    X = A[:, :, 3]/asp + .5; Y = .5 - A[:, :, 4]; V = A[:, :, 7] > 0; go = np.linalg.norm(np.diff(A[:, :, :3], axis=0), axis=2) * A[1:, :, 5]; go[V[1:] != V[:-1]] = 9
    def cover(f, x, y, slow):
        q = slice(max(0, f - 3), f + 2); near = (np.abs(X[q] - x) < A[q, :, 6]/asp + .08) & (np.abs(Y[q] - y) < A[q, :, 6] + .05) & V[q]
        return bool((near.any(0) & ((go[q].max(0) > (.002 if slow else .012)) | loop)).any()) if go[q].size else False
    return cover

def picture_check(s, fr, G, cover):
    """From the pictures: what the 3D record cannot know, such as surfaces that flicker."""
    E = []; h, w = G.shape[1:]; n = len(fr); R, C = h // TH, w // TW
    tiles = lambda D: np.abs(D)[:, :R*TH, :C*TW].reshape(-1, R, TH, C, TW).mean((2, 4)); Gs = G.astype('i2')
    at = lambda m: (lambda y, x: ((x + .5)*TW/w, (y + .5)*TH/h, .09))(*np.unravel_index(int(np.argmax(m)), m.shape))
    seq = np.nonzero(np.diff(fr) == 1)[0]; nxt = set(seq.tolist())
    if n > 1:                                                              # frozen: nothing changes anywhere for .8 s
        still = tiles(np.diff(Gs, axis=0)).max((1, 2)) < .35; run = 0
        for i in range(n):
            if i < n - 1 and still[i]: run += 1; continue
            if run and (fr[i] - fr[i-run]) / P.fps >= .8: E.append((fr[i-run], 'frozen', f'nothing moves for {(fr[i]-fr[i-run])/P.fps:.1f} s', None))
            run = 0
    mid = [i for i in range(1, n - 1) if i in nxt and i - 1 in nxt]
    if mid:
        i = np.array(mid); d1 = tiles(Gs[i] - Gs[i-1]); d2 = tiles(Gs[i+1] - Gs[i]); dd = tiles(Gs[i+1] - Gs[i-1]); lo = np.minimum(d1, d2)
        odd = (lo > 9) & (lo > 2.5 * dd)                                   # differs from both neighbours, which agree with each other
        shaky = (lo > 5) & (lo > 1.05 * dd); often = shaky.sum(0); need = max(5, .5 * len(i)); osc = often >= need
        ctr = lambda q: ((q[1] + .5)*TW/w, (q[0] + .5)*TH/h)
        def slid(k, m, q, r=8):                                            # is this piece of frame k simply somewhere close by in frame m?
            y, x = q[0]*TH, q[1]*TW; T = Gs[k, y:y+TH, x:x+TW]; W_ = np.lib.stride_tricks.sliding_window_view(Gs[m, max(0, y-r):y+TH+r, max(0, x-r):x+TW+r], (TH, TW))
            return np.abs(W_ - T).mean((2, 3)).min() < .55 * np.abs(Gs[m, y:y+TH, x:x+TW] - T).mean()
        for j, *q in zip(*np.nonzero(odd)): odd[(j, *q)] = not cover(fr[i[j]], *ctr(q), False) and not (slid(i[j], i[j]-1, q) and slid(i[j], i[j]+1, q))
        for q in zip(*np.nonzero(osc)): osc[q] = sum(cover(fr[k], *ctr(q), True) or slid(k, k-1, q) for k in i[::3]) < .5 * len(i[::3])
        for j in np.nonzero(odd.any((1, 2)) & (odd.sum(0).max() < .3 * len(i)))[0]: E.append((fr[i[j]], 'flash', 'one frame differs from the frames around it', at(lo[j] * odd[j])))
        if osc.any(): E.append((fr[i[0]], 'flicker', f'{osc.mean()*100:.0f}% of the picture flickers or shakes in {often.max()} of {len(i)} frames', at(often * osc)))
    return merge(E)

f_ = ImageFont.truetype(str(c.FONT), 24)
def strip(d, fr, start, title, box=None, n=8):
    """n drawn frames in a row from index start, as one row."""
    I = fr[max(0, min(start, len(fr) - n)):][:n]; ims = [Image.open(d / f'{f:05d}.jpg').convert('RGB') for f in I]; w = 280 if ims[0].width > ims[0].height else 200; h = round(w * ims[0].height / ims[0].width); T = Image.new('RGB', (w*n, h + 32), '#111'); D = ImageDraw.Draw(T); D.text((6, 2), title, fill='#fff', font=f_)
    for i, (f, im) in enumerate(zip(I, ims)):
        T.paste(im.resize((w, h)), (i*w, 32)); D.text((i*w + 5, h + 6), f'{f}', fill='#ffd21f', font=f_, stroke_width=2, stroke_fill='#000')
        if box: r = max(14, min(.3, box[2]) * h / 2 * 1.2); x, y = i*w + box[0]*w, 32 + box[1]*h; D.rectangle((max(i*w, x-r), max(32, y-r), min(i*w + w - 2, x+r), min(h + 30, y+r)), outline='#ff3b30', width=3) if 0 <= box[0] <= 1 and 0 <= box[1] <= 1 else None
    return T
def stack(rows, name, per):
    for i in range(0, len(rows), per):
        q = rows[i:i+per]; T = Image.new('RGB', (q[0].width, sum(r.height for r in q)), '#111'); y = 0
        for r in q: T.paste(r, (0, y)); y += r.height
        T.save(out / f'{name}_{i//per+1:02d}.jpg', quality=86)

def shot(s):
    d = F / s['id']; fr = sorted(int(x.stem) for x in d.glob('0*.jpg'))
    if not fr or not (d / 'done.txt').exists(): c.die(f'shot {s["id"]} is not rendered; run render.py' + (' --draft' if a.draft else ''))
    def small(f): im = Image.open(d / f'{f:05d}.jpg'); im.draft('L', (180, 180)); return np.asarray(im.convert('L').resize((180, round(180 * im.height / im.width)), Image.BOX))
    G = np.stack([small(f) for f in fr]); rec = (d / 'motion.npz').exists(); E = (scene_check(s, d) if rec else []) + picture_check(s, np.array(fr), G, moving(s, d))
    jumps = [e[0] for e in E if e[1] in ('jump', 'flash') and len(e[2]) > 0]; E = [e for e in E if not (e[2].startswith('one frame differs') and any(abs(e[0] - j) <= 2 for j in jumps if j != e[0]))]
    A = np.abs(np.diff(G.astype('i2'), axis=0)).mean((1, 2)) if len(fr) > 1 else np.zeros(1); n = 8; m = np.convolve(A, np.ones(n - 1), 'valid') if len(A) >= n - 1 else A; busy = int(np.argmax(m))
    T = lambda f: s['start'] + (f - 1) / P.fps
    return s, rec, [(T(e[0]), *e[1:]) for e in E], strip(d, fr, busy, f'{s["id"]}  busiest moment, from {T(fr[busy]):.2f}s'), [strip(d, fr, int(np.searchsorted(fr, e[0])) - 3, f'{s["id"]}  {T(e[0]):.2f}s  {e[1]}: {e[2]}', e[3]) for e in E]
with ThreadPoolExecutor(6) as ex: R = list(ex.map(shot, S))
stack([r[3] for r in R], 'shots', 4); stack([x for r in R for x in r[4]], 'check', 4); L = [(s['id'], *e[:3]) for s, _, E, _, _ in R for e in E]; no = [r[0]['id'] for r in R if not r[1]]
for i, t, k, x in L: print(f'CHECK {i:<16} {t:6.2f}s  {k:<8} {x}')
if no: print(f'NOTE  pictures only, no 3D record (rendered before this check existed): {", ".join(no)}')
if not want: c.wr(P.build / f'motion_{"draft" if a.draft else "final"}.json', {'stamps': {s['id']: (F / s['id'] / 'done.txt').read_text() for s in S}, 'findings': L})
print(f'{len(L)} moments to look at. Open every image in {out}: check_* shows them, shots_* shows the busiest moment of each shot.' if L else f'NOTHING SUSPICIOUS. Still open shots_* in {out}: the check cannot judge whether a movement looks natural.')
