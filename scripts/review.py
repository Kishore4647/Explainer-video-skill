"""review.py <project> [--check]  - the audience's seat, before the final render.
Builds build/review/: assets and shots as large pictures, each shot with the words heard during it. Look at every one as a viewer who knows nothing,
write what you see in build/review/review.json, fix, preview again, until every entry says "ok". render.py refuses the final until then."""
import sys; import common as c
QS = ('seen', 'matches_words', 'fault', 'could_be_richer')
def state(P): f = P.build / 'review/review.json'; return c.rd(f) if f.exists() else {}
def problems(r):
    if r.get('verdict') != 'ok': return 'verdict is not ok'
    if any(len(str(r.get(q, '')).strip()) < 4 for q in QS): return 'answers missing'
def missing(P, keys):
    R = state(P); A = P.build / 'assets'; o = [i for i, k in keys.items() if R.get(i, {}).get('key') != k or problems(R[i])]
    for d in sorted(A.iterdir()) if A.exists() else []:
        r = R.get('asset ' + d.name, {})
        if r.get('key') != (d / 'key.txt').read_text() or problems(r): o.append('asset ' + d.name)
    return o if A.exists() else o + ['the assets themselves (render.py --assets)']
def build(P):
    from PIL import Image, ImageDraw, ImageFont, features; import sheet; from overlay import Builder; from concurrent.futures import ThreadPoolExecutor
    D = P.build / 'review'; D.mkdir(exist_ok=True); [x.unlink() for x in D.glob('*.jpg')]; R = state(P); N = {}; Builder(P, 'preview').build(); st = P.build / 'stills'; st.mkdir(exist_ok=True)
    A = P.build / 'assets'
    if A.exists():
        sheet.assets(P)
        for d in sorted(A.iterdir()): k = (d / 'key.txt').read_text(); n = 'asset ' + d.name; N[n] = R[n] if R.get(n, {}).get('key') == k else {'key': k, **{q: '' for q in QS}, 'verdict': 'look'}
    J = []; f1 = ImageFont.truetype(str(c.FONT), 30, layout_engine=ImageFont.Layout.RAQM if features.check('raqm') else ImageFont.Layout.BASIC); f2 = ImageFont.truetype(str(c.FONT), 22)
    for s in P.shots:
        d = P.build / 'preview' / s['id']; F = sorted(d.glob('0*.jpg'))
        if not F or not (d / 'key.txt').exists(): c.die(f'shot {s["id"]}: run render.py --preview first')
        k = (d / 'key.txt').read_text(); N[s['id']] = R[s['id']] if R.get(s['id'], {}).get('key') == k else {'key': k, **{q: '' for q in QS}, 'verdict': 'look'}
        J += [(s, f, s['start'] + (int(f.stem) - 1) / P.fps, st / f'r_{s["id"]}_{f.stem}.png') for f in F]
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: sheet._still(P, j[1], j[2], j[3]), J))
    rows = []
    for s in P.shots:
        I = [Image.open(j[3]).convert('RGB') for j in J if j[0] is s]; w = 960 if P.wide else 480; h = round(w * I[0].height / I[0].width); col = 2 if P.wide else 4; T = Image.new('RGB', (w * col, 74 + h * -(-len(I) // col)), '#111'); g = ImageDraw.Draw(T)
        g.text((8, 2), f'{s["id"]}  {s["start"]:.2f}-{s["end"]:.2f}s   HEARD: ' + ' '.join(x['w'] for x in P.words if s['start'] - .05 <= x['s'] < s['end'] - .05), fill='#ffd21f', font=f1); g.text((8, 42), 'MEANT: ' + s['shows'][:170], fill='#ddd', font=f2)
        for i, x in enumerate(I): T.paste(x.resize((w, h)), (i % col * w, 74 + i // col * h))
        T.save(D / f'{P.shots.index(s)+1:02d}_{s["id"]}.jpg', quality=88)
    c.wr(D / 'review.json', N); todo = [k for k, v in N.items() if v['verdict'] != 'ok']
    print(f'Look at every image in {D} and in {P.build / "asset_sheets"}. To judge: {len(todo)}: {", ".join(todo)}')
if __name__ == '__main__':
    c.ensure(); P = c.Project(next(x for x in sys.argv[1:] if not x.startswith('--'))).load()
    if '--check' in sys.argv:
        b = {k: problems(v) for k, v in state(P).items() if problems(v)}; [print('OPEN', k, '-', v) for k, v in b.items()]; print('REVIEW OPEN' if b or not state(P) else 'REVIEW PASSED'); sys.exit(bool(b) or not state(P))
    build(P)
