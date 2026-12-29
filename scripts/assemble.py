"""assemble.py <project>  -> final.mp4 : frames + insets + overlays + voice + sfx, -14 LUFS."""
import sys, io, json, re, subprocess, wave; import common as c; c.ensure()
import numpy as np; from PIL import Image, ImageDraw, JpegImagePlugin; from overlay import Builder; import sfx
P = c.Project(sys.argv[1]).load(); W, H = P.size; F = P.build / 'frames'
for s in P.shots + P.insets:
    n = len(list((F / s['id']).glob('0*.jpg')))
    if n != s['f1'] - s['f0']: c.die(f'shot {s["id"]} has {n} of {s["f1"]-s["f0"]} frames; run render.py again')
dim = {s['id']: Image.open(F / s['id'] / '00001.jpg').size for s in P.shots}
if len(set(dim.values())) > 1: c.die(f'shots were rendered with different --quality settings: {dim}. Run render.py again without --shots')
fw, fh = dim[P.shots[0]['id']]; b = Builder(P).build()
for q in b.problems: print('WARN ', q)
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(P.audio), '-f', 'f32le', '-ac', '2', '-ar', str(sfx.SR), '-'], capture_output=True, check=True).stdout
v = np.frombuffer(raw, 'f4').reshape(-1, 2).copy(); N = round(P.total / P.fps * sfx.SR); v = np.pad(v[:N], ((0, max(0, N - len(v))), (0, 0)))
act = np.abs(v).max(1); rms = float(np.sqrt((v[act > .02]**2).mean())) if (act > .02).any() else .1
for i, x in enumerate(P.sb.get('sfx', [])):
    t = P.t(x['at']); d = max(.1, P.t(x['until']) - t) if 'until' in x else None; y = sfx.make(x['name'], d, i); g = rms * 10**((x.get('gain', 0) - (11 if x['name'] in sfx.LOOP else 3)) / 20); k = int(t * sfx.SR)
    y = y[:max(0, N - k)]; v[k:k+len(y)] += (y * g)[:, None]
mu = P.sb.get('music')
if mu:
    if not mu.get('licence'): c.die('music needs a "licence" note proving you may use it')
    m = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-stream_loop', '-1', '-i', str(P.dir / mu['file']), '-t', str(P.dur), '-f', 'f32le', '-ac', '2', '-ar', str(sfx.SR), '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2)[:N]
    v[:len(m)] += m * rms / (np.sqrt((m**2).mean()) + 1e-9) * 10**(mu.get('gain', -20) / 20)
v /= max(1, np.abs(v).max() / .98)
with wave.open(str(P.build / 'mix.wav'), 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(sfx.SR); f.writeframes((v * 32767).astype('<i2').tobytes())
LN = 'loudnorm=I=-14:TP=-1.5:LRA=11'; r = c.run(['ffmpeg', '-hide_banner', '-i', P.build / 'mix.wav', '-af', LN + ':print_format=json', '-f', 'null', '-']).stderr; m = json.loads(r[r.rindex('{'):r.rindex('}')+1])
af = f"{LN}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,aresample=48000"
vf = f'scale={W}:{H}:flags=lanczos,hqdn3d=1.2:1.2:3:3,' + c.GRADE + ',unsharp=5:5:0.45,ass=overlay.ass:fontsdir=fonts'
cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', str(P.fps), '-i', '-', '-i', 'mix.wav']; g = f'[0:v]{vf}[v]'
if P.brand.get('logo'):
    z = round(96 * W / 1080); L = Image.open(P.dir / P.brand['logo']).convert('RGBA').resize((z*4, z*4)); k = Image.new('L', L.size, 0); ImageDraw.Draw(k).ellipse((0, 0, z*4-1, z*4-1), fill=255)
    bgd = Image.new('RGBA', L.size, 'white'); bgd.alpha_composite(L); bgd.putalpha(k); ImageDraw.Draw(bgd).ellipse((4, 4, z*4-5, z*4-5), outline='white', width=12); bgd.resize((z, z), Image.LANCZOS).save(P.build / 'logo.png')
    cmd += ['-loop', '1', '-framerate', str(P.fps), '-i', 'logo.png']; g += f";[v][2:v]overlay={round(W*.034)}:{round(W*.05)}:enable='gte(t,{b.bug_from:.3f})'[o]"
out = '[o]' if P.brand.get('logo') else '[v]'
cmd += ['-filter_complex', g + f';{out}format=yuv420p[f]', '-map', '[f]', '-map', '1:a', '-af', af, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-frames:v', str(P.total), str(P.dir / 'final.mp4')]
px = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=P.build)
R = round(fw * .235); mk = Image.new('L', (R*4, R*4), 0); ImageDraw.Draw(mk).ellipse((0, 0, R*4, R*4), fill=255); mk = mk.resize((R*2, R*2), Image.LANCZOS)
try:
    for s in P.shots:
        for i in range(s['f0'], s['f1']):
            d = (F / s['id'] / f"{i - s['f0'] + 1:05d}.jpg").read_bytes(); live = [q for q in P.insets if q['f0'] <= i < q['f1']]
            if live:
                src = Image.open(io.BytesIO(d)); ss = JpegImagePlugin.get_sampling(src); im = src.convert('RGB')      # keep the pixel format constant for ffmpeg
                for q in live:
                    j = i - q['f0']; u = min(1, (j + 1) / 6, (q['f1'] - i) / 5); rr = max(2, round(R * u)); x, y = (round(q.get('pos', [.72, .68])[0]*fw), round(q.get('pos', [.72, .68])[1]*fh)); ImageDraw.Draw(im).ellipse((x-rr-6, y-rr-6, x+rr+6, y+rr+6), fill='#ffd21f')
                    im.paste(Image.open(F / q['id'] / f'{j+1:05d}.jpg').resize((rr*2, rr*2), Image.LANCZOS), (x-rr, y-rr), mk.resize((rr*2, rr*2)))
                o = io.BytesIO(); im.save(o, 'JPEG', quality=96, subsampling=max(0, ss)); d = o.getvalue()
            px.stdin.write(d)
    px.stdin.close()
except (BrokenPipeError, OSError): pass
if px.wait(): c.die('final encode failed (see message above)')
print('wrote', P.dir / 'final.mp4')
