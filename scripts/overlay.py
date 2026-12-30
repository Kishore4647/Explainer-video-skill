"""Builds build/overlay.ass from storyboard overlays + tracked 3D anchors. libass shapes Tamil/Indic text correctly."""
import math, json
import common as c
W, H = 1080, 1920
COL = {'yellow': '#ffd21f', 'white': '#ffffff', 'red': '#ff3b30', 'green': '#35d07f', 'orange': '#ff8a00', 'blue': '#4db8ff'}
TYPES = {'hook', 'label', 'callout', 'cross', 'tick', 'checklist', 'meter', 'gauge', 'arrow', 'counter', 'subscribe', 'ring'}
def ac(h): h = COL.get(h, h).lstrip('#'); return f'&H{h[4:6]}{h[2:4]}{h[0:2]}&'.upper()
def ts(t): t = max(0, round(t * 100)); return f'{t//360000}:{t//6000%60:02d}:{t//100%60:02d}.{t%100:02d}'
_f = {}
def width(txt, size):
    from PIL import ImageFont
    f = _f.setdefault(100, ImageFont.truetype(str(c.FONT), 100)); return f.getlength(txt) * size / 100 * .64   # libass sizes by line height
def esc(s): return s.replace('\\', '/').replace('{', '(').replace('}', ')').replace('\n', '\\N')
POP = r'\fscx40\fscy40\t(0,110,\fscx112\fscy112)\t(110,190,\fscx100\fscy100)\fad(0,110)'
def circ(x, y, r):
    k = r * .5523; return f'm {x-r:.0f} {y:.0f} b {x-r:.0f} {y-k:.0f} {x-k:.0f} {y-r:.0f} {x:.0f} {y-r:.0f} b {x+k:.0f} {y-r:.0f} {x+r:.0f} {y-k:.0f} {x+r:.0f} {y:.0f} b {x+r:.0f} {y+k:.0f} {x+k:.0f} {y+r:.0f} {x:.0f} {y+r:.0f} b {x-k:.0f} {y+r:.0f} {x-r:.0f} {y+k:.0f} {x-r:.0f} {y:.0f} '
def rrect(x, y, w, h, r):
    k = r * .4477; X, Y = x + w, y + h                                 # k = distance of bezier handles from the corner
    return (f'm {x+r:.0f} {y:.0f} l {X-r:.0f} {y:.0f} b {X-k:.0f} {y:.0f} {X:.0f} {y+k:.0f} {X:.0f} {y+r:.0f} l {X:.0f} {Y-r:.0f} b {X:.0f} {Y-k:.0f} {X-k:.0f} {Y:.0f} {X-r:.0f} {Y:.0f} '
            f'l {x+r:.0f} {Y:.0f} b {x+k:.0f} {Y:.0f} {x:.0f} {Y-k:.0f} {x:.0f} {Y-r:.0f} l {x:.0f} {y+r:.0f} b {x:.0f} {y+k:.0f} {x+k:.0f} {y:.0f} {x+r:.0f} {y:.0f} ')
def seg(x0, y0, x1, y1, w):
    d = math.hypot(x1-x0, y1-y0) or 1; nx, ny = -(y1-y0)/d*w/2, (x1-x0)/d*w/2
    return f'm {x0+nx:.0f} {y0+ny:.0f} l {x1+nx:.0f} {y1+ny:.0f} {x1-nx:.0f} {y1-ny:.0f} {x0-nx:.0f} {y0-ny:.0f} '

class Builder:
    def __init__(s, P, frames_dir='frames'):
        global W, H; W, H = (1920, 1080) if P.wide else (1080, 1920); s.z = .7 if P.wide else 1.
        s.P = P; s.ev = []; s.problems = []; s.boxes = []; s.fd = frames_dir; s._an = {}
    def add(s, a, b, tag, body, layer=1):
        if b > a: s.ev.append(f'Dialogue: {layer},{ts(a)},{ts(b)},D,,0,0,0,,{{{tag}}}{body}')
    def draw(s, a, b, shape, col, tag='', bord=0, layer=1, alpha='00', pos=(0, 0)):
        s.add(a, b, rf'\an7\pos({pos[0]:.0f},{pos[1]:.0f})\p1\1c{ac(col)}\1a&H{alpha}&\3c&H000000&\bord{bord}\shad0{tag}', shape, layer)
    def text(s, a, b, txt, x, y, size, col, an=5, tag=POP, bord=None, layer=3, track=True):
        lines = txt.split('\n'); w = max(width(l, size) for l in lines); k = min(1, .93 * W / w); size *= k; w *= k
        cx = {0: x - w/2, 1: x, 2: x - w}[{5: 0, 8: 0, 2: 0, 4: 1, 7: 1, 6: 2, 9: 2}[an]]
        nx = min(max(cx, .03 * W), .97 * W - w); x += nx - cx
        s.add(a, b, rf'\an{an}\pos({x:.0f},{y:.0f})\fs{size:.0f}\1c{ac(col)}\bord{size*.075 if bord is None else bord:.1f}{tag}', esc(txt), layer)
        if track: h = size * len(lines) * .8; s.boxes.append((a, b, nx, y - h/2, nx + w, y + h/2, txt))
        return nx, w
    def anchor(s, name, t):
        """Pixel position of a tracked 3D point at time t."""
        sh = s.P.shot_at(t)
        if sh['id'] not in s._an:
            p = s.P.build / s.fd / sh['id'] / 'anchors.json'; s._an[sh['id']] = c.rd(p) if p.exists() else None
        d = s._an[sh['id']]
        if d is None: return None
        if name not in d:
            m = f'anchor "{name}" is not defined in shot_{sh["id"]} (has: {", ".join(d) or "none"})'
            if m not in s.problems: s.problems.append(m)
            return None
        f = round((t - sh['start']) * s.P.fps) + 1; K = d[name]
        for a, b in zip(K, K[1:]):                                    # interpolate (previews track few frames)
            if a[0] <= f <= b[0]: u = (f - a[0]) / (b[0] - a[0]); return (a[1] + (b[1]-a[1])*u) * W, (a[2] + (b[2]-a[2])*u) * H
        q = K[0] if f < K[0][0] else K[-1]; return q[1] * W, q[2] * H
    def frames(s, a, b, step=1):
        F = s.P.fps; i0, i1 = round(a * F), round(b * F)
        for i in range(i0, i1, step): yield i / F, min(i + step, i1) / F
    def one(s, o):
        P = s.P; k = o['type']
        if k not in TYPES: c.die(f'overlay type "{k}" unknown; use {sorted(TYPES)}')
        a = P.t(o['at']); b = P.t(o['until']) if 'until' in o else min(P.shot_at(a)['end'], a + 2.2); col = o.get('color', 'yellow'); z_ = s.z; size = o.get('size', 122 * z_)
        x, y = (o['pos'][0] * W, o['pos'][1] * H) if 'pos' in o else (W/2, .27*H)
        mark = o.get('text') or k
        if b - a < .35: s.problems.append(f'overlay "{mark}" is on screen only {b-a:.2f}s')
        if 'anchor' in o:
            p = s.anchor(o['anchor'], a + .05)
            if p and not (0 <= p[0] <= W and 0 <= p[1] <= H): s.problems.append(f'overlay "{mark}": anchor {o["anchor"]} is off screen at {a:.2f}s (x={p[0]/W:.2f}, y={p[1]/H:.2f})')
        if k == 'hook':
            L = o['lines']
            for i, l in enumerate(L): s.text(a, b, l, W/2, (o.get('y', .1 if P.wide else .075) + i*(.092 if P.wide else .056)) * H, o.get('size', 112 * (.85 if P.wide else 1)), 'white' if i < len(L) - 1 else 'yellow', tag=POP if a > .1 else r'\fad(0,110)')
        elif k == 'label': s.text(a, b, o['text'], x, y, size, col)
        elif k == 'callout':
            size = o.get('size', 108 * z_); nx, w = s.text(a, b, o['text'], x, y, size, col, tag=r'\fad(120,110)')
            for t0, t1 in s.frames(a, b):
                p = s.anchor(o['anchor'], t0)
                if not p: break
                ex = min(max(p[0], nx + 20), nx + w - 20); ey = y + size*.36*(1 if p[1] > y else -1); u = min(1, (t0 - a) / .2 + .15); qx, qy = p[0] + (ex-p[0])*u, p[1] + (ey-p[1])*u
                s.draw(t0, t1, seg(*p, qx, qy, 5), 'white', bord=2, layer=2); s.draw(t0, t1, circ(*p, 11), 'yellow', bord=4, layer=2)
        elif k in ('cross', 'tick'):
            z = o.get('size', 130 * z_) / 2; p = s.anchor(o['anchor'], a + .05) if 'anchor' in o else (x, y)
            if p:
                sh = 'm {} {} l {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}'.format(*[round(z*(v+1)) for v in (-.72,-1,0,-.28,.72,-1,1,-.72,.28,0,1,.72,.72,1,0,.28,-.72,1,-1,.72,-.28,0,-1,-.72)]) if k == 'cross' else 'm {} {} l {} {} {} {} {} {} {} {} {} {}'.format(*[round(z*(v+1)) for v in (-1,.1,-.7,-.2,-.25,.25,.7,-.8,1,-.5,-.25,.85)])
                s.add(a, b, rf'\an5\pos({p[0]:.0f},{p[1]:.0f})\p1\1c{ac("red" if k == "cross" else "green")}\3c&H000000&\bord6{POP}', sh, 3)
        elif k == 'checklist':
            x, y = (x, y) if 'pos' in o else (.042*W, .135*H); rh = 72 * z_; q_ = 60 * z_
            for i, it in enumerate(o['items']):
                t0 = P.t(it['at']); t1 = P.t(it['done']); yy = y + i*rh; w = width(it['text'], q_) + 78 * z_
                for q0, q1, d in ((t0, t1, 0), (t1, b, 1)):
                    s.draw(q0, q1, rrect(x, yy, w, q_, 10), '#0d3b26' if d else '#3a3a3a', bord=0, alpha='18' if d else '50', layer=2)
                    if d: s.draw(q0, q1, seg(x+17*z_, yy+31*z_, x+26*z_, yy+41*z_, 7*z_) + seg(x+24*z_, yy+42*z_, x+42*z_, yy+18*z_, 7*z_), 'green', layer=3)
                    s.text(q0, q1, it['text'], x + (54 if d else 50)*z_, yy + 32*z_, q_, 'white' if d else '#d0d0d0', 4, '', 0, track=False)
                    if not d: s.text(q0, q1, '?', x + 18*z_, yy + 32*z_, q_, 'yellow', 4, '', 0, track=False)
                s.boxes.append((t0, b, x, yy, x + w, yy + q_, it['text']))
        elif k in ('meter', 'gauge', 'counter'):
            K = [(P.t(t), v) for t, v in o['keys']]
            def val(t):
                if t <= K[0][0]: return K[0][1]
                for (p, u), (q, v) in zip(K, K[1:]):
                    if t <= q: z = (t-p)/max(1e-6, q-p); z = z*z*(3-2*z); return u + (v-u)*z
                return K[-1][1]
            if k == 'meter':
                w, h = 74*z_, o.get('height', 330*z_); X, Y = x - w/2, y - h/2; s.text(a, b, o['text'], x, Y + h + 52*z_, 80*z_, col, tag=r'\fad(100,100)')
                s.draw(a, b, rrect(X-7, Y-7, w+14, h+14, 18), '#101010', layer=1); s.draw(a, b, rrect(X, Y, w, h, 12), '#8d949c', layer=1)
                for t0, t1 in s.frames(a, b):
                    v = max(0, min(1, val(t0)))
                    if v > .01: s.draw(t0, t1, f'm {X:.0f} {Y+h*(1-v):.0f} l {X+w:.0f} {Y+h*(1-v):.0f} {X+w:.0f} {Y+h:.0f} {X:.0f} {Y+h:.0f}', col, layer=2)
            elif k == 'gauge':
                r = o.get('radius', 105 * (.8 if P.wide else 1)); s.draw(a, b, circ(x, y, r), 'white', bord=9, layer=1)
                for i in range(9):
                    g = math.radians(-220 + 260*i/8); s.draw(a, b, seg(x+r*.72*math.cos(g), y+r*.72*math.sin(g), x+r*.9*math.cos(g), y+r*.9*math.sin(g), 9), 'green' if i < 5 else 'orange' if i < 7 else 'red', layer=2)
                if o.get('text'): s.text(a, b, o['text'], x, y + r + 58*z_, 88*z_, 'white', tag=r'\fad(100,100)')
                for t0, t1 in s.frames(a, b):
                    g = math.radians(-220 + 260*max(0, min(1, val(t0)))); s.draw(t0, t1, seg(x - 14*math.cos(g), y - 14*math.sin(g), x+r*.7*math.cos(g), y+r*.7*math.sin(g), 9) + circ(x, y, 12), '#1a1a1a', layer=2)
            else:
                lastv = None; st = a
                for t0, t1 in list(s.frames(a, b, 2)) + [(b, b)]:
                    v = f"{val(t0):,.{o.get('decimals', 0)}f}"
                    if v != lastv or t0 == b:
                        if lastv is not None: s.text(st, t0, o.get('prefix', '') + lastv + o.get('text', ''), x, y, size, col, tag='', track=False)
                        lastv, st = v, t0
        elif k == 'arrow':
            L = o.get('length', 230); g = {'up': 0, 'right': -90, 'down': 180, 'left': 90}.get(o.get('dir', 'up'), o.get('dir')); t = a
            sh = f'm 80 0 l 160 90 115 90 115 {L} 45 {L} 45 90 0 90'; dx, dy = -math.sin(math.radians(g))*34, -math.cos(math.radians(g))*34
            while t < b - .05:
                e = min(b, t + .6); s.add(t, e, rf'\an5\move({x:.0f},{y:.0f},{x+dx:.0f},{y+dy:.0f})\frz{g}\p1\1c{ac(col)}\3c&H000000&\bord8\fad({120 if t == a else 0},{100 if e == b else 0})', sh, 2); t = e
        elif k == 'ring':                                                      # follows one small thing the viewer must not lose
            r = o.get('size', 64 * z_) ; n = 0
            for t0, t1 in s.frames(a, b):
                p = s.anchor(o['anchor'], t0)
                if not p: break
                g = min(1, (t0 - a) / .2 + .1); s.add(t0, t1, rf'\an7\pos(0,0)\p1\1a&HFF&\3c{ac(col)}\bord{6*z_+1:.0f}\shad0\blur1', circ(*p, r * (2 - g)), 2)
        elif k == 'subscribe':
            y = o['pos'][1]*H if 'pos' in o else .15*H; s.add(a, b, rf'\an5\pos({W/2},{y:.0f})\p1\1c{ac("#ff0000")}\bord0\shad4{POP}', rrect(0, 0, 420, 96, 48)); s.text(a, b, o.get('text', 'SUBSCRIBE'), W/2, y + 5, 76, 'white', bord=0)
    def captions(s):
        """The user's script, word for word, in short lines timed to the voice. Times and text come from build/words.json only."""
        P = s.P; C = P.sb.get('captions', P.wide or P.form is not None)
        if not C: return
        C = C if isinstance(C, dict) else {}; size = C.get('size', 62 if P.wide else 78); lim = (.6 if P.wide else .82) * W; most = 7 if P.wide else 4; y = C.get('y', .905 if P.wide else .745) * H; col = ac(C.get('color', 'yellow'))
        hot = {int(str(h).lstrip('w')) for h in C.get('highlight', [])}; L = []; cur = []
        for w in P.words:
            t = ' '.join(x['w'] for x in cur + [w])
            if cur and (w['sent'] != cur[-1]['sent'] or w['s'] - cur[-1]['e'] > .45 or width(t, size) > lim or len(cur) >= most or cur[-1]['w'][-1] in ',;:' and len(cur) > 1): L.append(cur); cur = []
            cur.append(w)
        if cur: L.append(cur)
        for i in range(len(L) - 1, 0, -1):                                    # one lonely word joins its own sentence
            if len(L[i]) == 1 and L[i][0]['sent'] == L[i-1][-1]['sent'] and L[i][0]['s'] - L[i-1][-1]['e'] < .45 and width(' '.join(x['w'] for x in L[i-1] + L[i]), size) <= lim * 1.12: L[i-1] += L.pop(i)
        s.lines = L
        for i, q in enumerate(L):
            a = max(0, q[0]['s'] - .06); b = min(q[-1]['e'] + .5, L[i+1][0]['s'] - .06 if i + 1 < len(L) else P.dur); txt = ' '.join(x['w'] for x in q); w = width(txt, size); k = min(1, .93 * W / w)
            body = ' '.join((rf'{{\1c{col}}}' + esc(x['w']) + r'{\1c&HFFFFFF&}') if x['i'] in hot else esc(x['w']) for x in q)
            s.add(a, b, rf'\an5\pos({W/2},{y:.0f})\fs{size*k:.0f}\1c&HFFFFFF&\bord{size*.085:.1f}\shad2', body, 5); s.boxes.append((a, b, W/2 - w*k/2, y - size*.4, W/2 + w*k/2, y + size*.4, 'caption: ' + txt))
    def build(s):
        P, B = s.P, s.P.brand; O = P.sb.get('overlays', [])
        for o in O: s.one(o)
        s.captions()
        hooks = [P.t(o['until']) for o in O if o['type'] == 'hook' and P.t(o['at']) < .5]; s.bug_from = max(hooks, default=0)
        n0 = len(s.boxes); bx = (154 if B.get('logo') else 40) * (.85 if P.wide else 1); y1, y2, z1, z2 = (56, 90, 44, 26) if P.wide else (88, 128, 60, 32)
        if B.get('channel_name'): s.text(s.bug_from, P.dur, B['channel_name'], bx, y1, z1, 'white', 4, r'\fad(150,0)', 3, track=False)
        if B.get('sub_line'): s.text(s.bug_from, P.dur, B['sub_line'], bx, y2, z2, 'white', 4, r'\fad(150,0)', 2, track=False)
        for i, h in enumerate(B.get('handles', [])): s.text(0, P.dur, h, .985*W if P.wide else W/2, .055*H + i*30 if P.wide else .836*H + i*40, 30 if P.wide else 52 - 8*i, 'white', an=6 if P.wide else 5, tag=r'\1a&H28&', bord=2, track=False)
        for i, p in enumerate(s.boxes):
            for q in s.boxes[i+1:]:
                if min(p[1], q[1]) - max(p[0], q[0]) > .08 and min(p[4], q[4]) - max(p[2], q[2]) > 6 and min(p[5], q[5]) - max(p[3], q[3]) > 6: s.problems.append(f'texts overlap at {max(p[0], q[0]):.2f}s: "{p[6]}" and "{q[6]}"')
            if B.get('channel_name') and p[3] < (105 if P.wide else 150) and p[2] < (.25*W if P.wide else W) and p[1] > s.bug_from + .05: s.problems.append(f'"{p[6]}" covers the channel name; use y > 0.10')
            if not P.wide and p[5] > .82*H: s.problems.append(f'"{p[6]}" sits in the Shorts UI / handle area; use y < 0.80')
        head = f'[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: D,Explainer Baloo,90,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,0,0,0,0,100,100,0,0,1,6,2,5,0,0,0,1\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'
        (P.build / 'overlay.ass').write_text(head + '\n'.join(s.ev) + '\n', encoding='utf8')
        import shutil; d = P.build / 'fonts'; d.mkdir(exist_ok=True); shutil.copy2(c.FONT, d / c.FONT.name); return s
