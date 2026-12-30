"""Contact sheets with overlays burnt in, for visual review."""
import subprocess; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
import common as c
def _still(P, img, t, out):
    vf = f"scale={P.size[0]//3}:-2,{c.GRADE},setpts=PTS-STARTPTS+{t:.3f}/TB,ass=overlay.ass:fontsdir=fonts"
    c.run(['ffmpeg', '-v', 'error', '-y', '-i', img, '-vf', vf, '-frames:v', '1', '-fps_mode', 'passthrough', out], cwd=P.build)
def tile(ims, path, cols=None):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(c.FONT), 26); w, h = Image.open(ims[0][1]).size; cols = cols or (3 if w > h else 6); R = -(-len(ims) // cols); S = Image.new('RGB', (cols*w, R*(h + 34)), '#111'); d = ImageDraw.Draw(S)
    for i, (n, p) in enumerate(ims): x, y = i % cols * w, i // cols * (h + 34); S.paste(Image.open(p), (x, y + 34)); d.text((x + 6, y), n, fill='#fff', font=f)
    S.save(path, quality=88)
def assets(P):
    d = P.build / 'asset_sheets'; d.mkdir(exist_ok=True); [x.unlink() for x in d.glob('*.jpg')]
    for a in sorted((P.build / 'assets').iterdir()):
        q = sorted(a.glob('0*.jpg'))
        if q: tile([(f'{a.name}: {n}', f) for n, f in zip(('front', 'side', 'back', 'above', 'close'), q)], d / f'{a.name}.jpg', 3)
    print('look at every image in', d)
def preview(P, want=None):
    from overlay import Builder
    b = Builder(P, 'preview').build(); d = P.build / 'preview_sheets'; d.mkdir(exist_ok=True); st = P.build / 'stills'; st.mkdir(exist_ok=True)
    for x in d.glob('*.jpg'): x.unlink()
    J = []
    for s in P.shots:
        if want and s['id'] not in want: continue
        for f in sorted((P.build / 'preview' / s['id']).glob('0*.jpg')): t = s['start'] + (int(f.stem) - 1) / P.fps; J.append((f'{s["id"]} {t:.1f}s', f, t, st / f'{s["id"]}_{f.stem}.png'))
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: _still(P, j[1], j[2], j[3]), J))
    I = [(j[0], j[3]) for j in J]
    for s in P.insets:
        if not want or s['id'] in want:
            q = [(f'inset {s["id"]}', f) for f in sorted((P.build / 'preview' / s['id']).glob('0*.jpg'))]
            if q: tile(q, d / f'inset_{s["id"]}.jpg', 3)
    for i in range(0, len(I), 12): tile(I[i:i+12], d / f'sheet_{i//12+1:02d}.jpg')
    for q in b.problems: print('WARN ', q)
    print('look at every image in', d)
