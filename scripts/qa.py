"""qa.py <project>  - technical checks on final.mp4 plus a review sheet of the finished video."""
import sys, re, json, subprocess; import common as c; c.ensure()
from concurrent.futures import ThreadPoolExecutor; from PIL import Image, ImageStat; import sheet
P = c.Project(sys.argv[1]).load(); V = P.dir / 'final.mp4'; E, Wn = [], []
if not V.exists(): c.die('final.mp4 missing')
I = json.loads(c.run(['ffprobe', '-v', 'error', '-count_packets', '-show_streams', '-of', 'json', V]).stdout)['streams']; v = next(s for s in I if s['codec_type'] == 'video'); au = [s for s in I if s['codec_type'] == 'audio']
if [v['width'], v['height']] != P.size: E.append(f'size is {v["width"]}x{v["height"]}')
if int(v['nb_read_packets']) != P.total: E.append(f'{v["nb_read_packets"]} frames, expected {P.total}')
if not au: E.append('no audio stream')
elif abs(float(au[0]['duration']) - P.dur) > .15: E.append(f'audio {au[0]["duration"]}s, narration {P.dur:.2f}s')
def probe(k): return c.run(['ffmpeg', '-hide_banner', '-i', V, *k, '-f', 'null', '-']).stderr
with ThreadPoolExecutor(2) as ex: L, B = ex.map(probe, (['-vn', '-af', 'ebur128=peak=true'], ['-an', '-vf', 'scale=270:-2,blackdetect=d=0.1:pix_th=0.06,freezedetect=n=-62dB:d=1.2']))
lu = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', L)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+) dBFS', L)[-1])
if abs(lu + 14) > 1: E.append(f'loudness {lu} LUFS (target -14)')
if pk > -.8: E.append(f'peak {pk} dBFS too hot')
for x in re.findall(r'black_start:([\d.]+)', B): E.append(f'black picture at {float(x):.2f}s')
for x in re.findall(r'freeze_start: ([\d.]+)', B): Wn.append(f'picture is frozen from {float(x):.2f}s: add camera or part motion in shot {P.shot_at(float(x))["id"]}')
T = [(s, s['start'] + (s['end'] - s['start']) * u) for s in P.shots for u in (.25, .8)]; st = P.build / 'stills'; st.mkdir(exist_ok=True)
def grab(j): p = st / f'q_{j[1]:07.2f}.png'; c.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{j[1]:.3f}', '-i', V, '-frames:v', '1', '-vf', f'scale={P.size[0]//3}:-2', p]); return f'{j[0]["id"]} {j[1]:.1f}s', p
with ThreadPoolExecutor(4) as ex: G = list(ex.map(grab, T))
for n, p in G:
    m = ImageStat.Stat(Image.open(p).convert('L')); 
    if m.mean[0] < 32: Wn.append(f'{n}: very dark (mean {m.mean[0]:.0f}/255)')
    if m.mean[0] > 222: Wn.append(f'{n}: washed out (mean {m.mean[0]:.0f}/255)')
    if m.stddev[0] < 12: Wn.append(f'{n}: almost empty picture')
d = P.build / 'final_sheets'; d.mkdir(exist_ok=True)
for x in d.glob('*.jpg'): x.unlink()
for i in range(0, len(G), 12): sheet.tile(G[i:i+12], d / f'final_{i//12+1:02d}.jpg')
mo = P.build / 'motion_final.json'; mo = c.rd(mo) if mo.exists() else None; now = {s['id']: (P.build / 'frames' / s['id'] / 'done.txt').read_text() for s in P.shots + P.insets}
if not mo: E.append('movement not checked: run motion.py')
elif mo['stamps'] != now: E.append('pictures changed since the movement check: run motion.py again')
else: Wn += [f'movement, {i} {t:.2f}s: {k}, {x}' for i, t, k, x in mo['findings']]
if P.form:                                                              # is the voice in the finished file exactly where it is in the recording?
    import numpy as np
    def env(f, *k): x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', str(f), '-vn', '-ac', '1', '-ar', '8000', '-f', 's16le', '-'], capture_output=True, check=True).stdout, '<i2').astype('f4'); x = np.abs(x[:len(x)//40*40]).reshape(-1, 40).mean(1); return x - x.mean()
    x, y = env(P.audio), env(V); m = min(len(x), len(y)); x, y = x[:m], y[:m]; lag = max(range(-80, 81), key=lambda q: float((x[max(0, -q):m - max(0, q)] * y[max(0, q):m - max(0, -q)]).sum())) * 5
    print(f'voice offset {lag} ms')
    if abs(lag) > 40: E.append(f'the voice is {lag} ms away from the recording')
    sy = P.build / 'sync_final.json'; sy = c.rd(sy) if sy.exists() else None
    if not sy: E.append('sound and picture not compared: run sync.py')
    elif sy['stamps'] != now: E.append('pictures changed since the sync check: run sync.py again')
    elif sy['bad']: E.append(f'{sy["bad"]} beats are not on their word: see sync.py')
from overlay import Builder; Wn += Builder(P).build().problems
print(f'{P.dur:.2f}s, {len(P.shots)} shots, {lu} LUFS, peak {pk} dBFS')
for e in E: print('ERROR', e)
for w in Wn: print('WARN ', w)
print('look at every image in', d); print('FAILED' if E else 'PASSED'); sys.exit(1 if E else 0)
