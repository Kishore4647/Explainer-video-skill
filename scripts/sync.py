"""sync.py <project> [--draft]  - measures whether each picture event happens on its spoken word.
Every shot in storyboard.json lists beats:  {"at":"w14","part":"mars","does":"inview|appears|moves|turns"}  or  {"at":"w14","text":"13"}
part = first letters of the object's name in Blender. inview: seen, large enough, while the word is said (default). appears: comes into view on it. moves: is moving on it. turns: is turning round on it (a wheel, a pipe, a knob that stays in its place). A small thing made visible by its glow or a ring needs its own "size", for example .004 (share of the frame height; default .02)."""
import argparse, sys; import common as c; c.ensure()
import numpy as np
p = argparse.ArgumentParser(); p.add_argument('project'); p.add_argument('--draft', action='store_true'); a = p.parse_args()
P = c.Project(a.project).load(); F = P.build / ('draft' if a.draft else 'frames'); asp = P.size[0] / P.size[1]; O = [{'text': 'SUBSCRIBE', **o} if o.get('type') == 'subscribe' else o for o in P.sb.get('overlays', [])]; bad = n = 0; rows = []
def text_at(b, t):
    q = [P.t(o['at']) for o in O if b['text'].lower() in ' '.join([str(o.get('text', '')), *o.get('lines', []), *(i['text'] for i in o.get('items', []))]).lower()]
    q += [P.t(o['keys'][-1][0]) for o in O if o.get('type') == 'counter' and b['text'].lower() in str(o.get('text', '')).lower()]     # a counter is on time when it reaches its value
    for o in O:
        q += [P.t(i['at']) for i in o.get('items', []) if b['text'].lower() in i['text'].lower()]
    if not q: return False, 'no such text on screen'
    d = min((x - t for x in q), key=abs); return abs(d) <= .35, f'text {d:+.2f}s from the word'
for s in P.shots:
    f = F / s['id'] / 'motion.npz'
    if not f.exists(): c.die(f'shot {s["id"]} has no motion record; run render.py' + ' --draft' * a.draft)
    z = np.load(f); A = z['a']; who = z['who']; N = len(A)
    for b in s.get('beats', []):
        t = P.t(b['at']); w = next((w for w in P.words if abs(w['s'] - t) < .02 or w['s'] <= t < w['e']), None); i = min(N - 1, max(0, round((t - s['start']) * P.fps))); n += 1; said = w['w'] if w else '-'
        if 'text' in b: ok, why = text_at(b, t)
        else:
            J = [j for j, x in enumerate(who) if x.split('.')[0].startswith(b['part'])]; does = b.get('does', 'inview')
            if not J: ok, why = False, f'nothing named "{b["part"]}" in the shot (has: {", ".join(sorted({x.split(".")[0] for x in who})[:12])})'
            else:
                X, Y, Z, V = A[:, J, 3] / asp, A[:, J, 4], A[:, J, 6], A[:, J, 7] > 0; need = b.get('size', .02)
                seen = V & (np.abs(X) < .5 + Z / asp * .3) & (np.abs(Y) < .5 + Z * .3) & (Z > need)
                if 'box' in z:           # long parts: count what lies inside the picture, even when their middle does not
                    bx = z['box'][:, J]; w_ = np.clip(bx[..., 2]/asp, -.5, .5) - np.clip(bx[..., 0]/asp, -.5, .5); h_ = np.clip(bx[..., 3], -.5, .5) - np.clip(bx[..., 1], -.5, .5); big = np.maximum(w_*asp, h_); seen |= V & (big > need) & (np.minimum(w_*asp, h_) > .002); Z = np.where(seen, np.maximum(Z, 0), Z)
                any_ = seen.any(1); e = min(N, i + max(4, round(((w['e'] - w['s']) if w else .3) * P.fps)))
                if does == 'inview': ok = any_[i:e].mean() > .8; why = f'in view {any_[i:e].mean():.0%} of the word, size {Z[i:e][seen[i:e]].max() if seen[i:e].any() else 0:.2f}'
                elif does == 'appears':
                    on = np.nonzero(any_)[0]; st = [k for k in on if k == 0 or not any_[k-1]]; d = min(((k - i) / P.fps for k in st), key=abs) if st else 99; ok = -.5 <= d <= .3; why = f'comes into view {d:+.2f}s from the word' if st else 'never comes into view'
                elif does == 'turns':
                    if 'turn' not in z: c.die('this render was made before turning was recorded: render the shot again')
                    q = (z['turn'][:, J]*seen).max(1)[max(0, i-6):i+10]; ok = len(q) > 0 and q.max() > .5; why = f'turns {q.max()*P.fps if len(q) else 0:.0f} degrees per second'
                else:
                    v = (np.linalg.norm(np.diff(A[:, J, :3], axis=0), axis=2) * A[1:, J, 5] * seen[1:]).max(1); q = v[max(0, i-6):i+10]; ok = len(q) > 0 and q.max() > .0015; why = f'moves {q.max()*P.fps*100 if len(q) else 0:.0f}% of the height per second'
        bad += not ok; rows.append(ok); print(f'{"ok  " if ok else "MISS"} {s["id"]:<14} {t:6.2f}s "{said}"  {b.get("part") or b.get("text")} {b.get("does", "") if "part" in b else "text"}: {why}')
v = [s['start'] - min((w['s'] for w in P.words if w['s'] >= s['start'] - .05), default=s['start']) for s in P.shots[1:]]
late = [(s['id'], -x) for s, x in zip(P.shots[1:], v) if -x > .8]
for i, x in late: print(f'NOTE cut to {i} comes {x:.2f}s before anyone speaks')
c.wr(P.build / f'sync_{"draft" if a.draft else "final"}.json', {'stamps': {s['id']: (F / s['id'] / 'done.txt').read_text() for s in P.shots + P.insets}, 'bad': int(bad), 'beats': n})
print(f'{n - bad} of {n} beats on their word.', 'IN SYNC' if not bad else 'OUT OF SYNC: move the event (S.w(n)) or the cut, not the check'); sys.exit(1 if bad else 0)
