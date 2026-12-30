"""history - topic pack for explainers about forts, temples, ships, old weapons and the people around them.
In scene.py:  import history as hs      Metres everywhere, times in seconds relative to the shot, fronts face -Y.
Shapes are generic. For a real monument set its real proportions, tier count and colours, and check a source."""
import math, random
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
import mk as k

# ------------------------------------------------------------ mesh collector and stone
class Acc:
    """Collects many closed pieces, each with its own shade, into one object."""
    def __init__(s): s.V, s.F, s.S = [], [], []
    def add(s, v, f, shade=.5, M=None):
        n = len(s.V); s.V += [tuple(M @ Vector(p)) for p in v] if M is not None else [tuple(p) for p in v]; s.F += [tuple(i + n for i in q) for q in f]; s.S += [shade]*len(v); return s
    def box(s, c, d, ch=0., shade=.5, M=None):
        """Box; ch bevels the edges of the front and back faces, like dressed stone."""
        if not ch: return s.add(k._boxv(c, d), k._BF, shade, M)
        x, y, z = c; a, b, e = (q/2 for q in d); ch = min(ch, a*.4, b*.4, e*.4); R = []
        for yy, i in ((-b, ch), (-b + ch, 0), (b - ch, 0), (b, ch)): R += [(x-a+i, y+yy, z-e+i), (x+a-i, y+yy, z-e+i), (x+a-i, y+yy, z+e-i), (x-a+i, y+yy, z+e-i)]
        F = [(0, 1, 2, 3), (15, 14, 13, 12)] + [(4*j+i, 4*j+4+i, 4*j+4+(i+1) % 4, 4*j+(i+1) % 4) for j in range(3) for i in range(4)]; return s.add(R, F, shade, M)
    def prism(s, poly, depth, shade=.5, M=None, y=0.):
        n = len(poly); return s.add([(a, y - depth/2, b) for a, b in poly] + [(a, y + depth/2, b) for a, b in poly], [tuple(range(n)), tuple(range(2*n - 1, n - 1, -1))] + [(i, i+n, (i+1) % n + n, (i+1) % n) for i in range(n)], shade, M)
    def turned(s, prof, seg=10, shade=.5, M=None, start=0.):
        v = [(r*math.cos(start + 2*math.pi*i/seg), r*math.sin(start + 2*math.pi*i/seg), h) for r, h in prof for i in range(seg)]; n = len(prof)
        return s.add(v, [tuple(range(seg)), tuple(range(n*seg - 1, (n-1)*seg - 1, -1))] + [(j*seg+i, j*seg+(i+1) % seg, (j+1)*seg+(i+1) % seg, (j+1)*seg+i) for j in range(n-1) for i in range(seg)], shade, M)
    def obj(s, m, name='pieces', smooth=False, loc=(0, 0, 0)):
        o = k._obj(name, s.V, s.F, m, smooth, 40, loc); a = o.data.attributes.new('var', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.array(s.S, 'f')); return o

STONES = {'granite': ('#77716a', '#b9b0a2'), 'sandstone': ('#a8743f', '#ddb27a'), 'red': ('#8a3b26', '#c56a48'), 'laterite': ('#7c3a22', '#b5643c'), 'lime': ('#c9bda5', '#efe7d6'), 'brick': ('#8c3a26', '#c4684a'), 'mud': ('#8d6238', '#c39a66'), 'timber': ('#4a2a16', '#8a5a34')}
def stone(kind='granite', moss=.35):
    """Weathered masonry; every block made with Acc/masonry gets its own shade."""
    c1, c2 = STONES.get(kind, kind if isinstance(kind, tuple) else (kind, kind)); key = ('stone', c1, c2, moss)
    if key in k._mats: return k._mats[key]
    m, nt, b = k._newmat('stone'); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'var'; base = k._ramp(nt, a.outputs['Fac'], [(0, k.hexc(c1)), (1, k.hexc(c2))]); v = k._coord(nt)
    def mul(x, y, f=1.):
        q = nt.nodes.new('ShaderNodeMixRGB'); q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = f; nt.links.new(x, q.inputs[1]); nt.links.new(y, q.inputs[2]); return q.outputs[0]
    n = k._noise(nt, v, 5, 7, .7); big = k._noise(nt, v, .45, 5, .65)
    c = mul(base, k._ramp(nt, n, [(.3, (.55,)*3 + (1,)), (.55, (1,)*4)])); c = mul(c, k._ramp(nt, big, [(.32, (1 - moss, 1 - moss*.9, 1 - moss*1.1, 1)), (.55, (1,)*4)])); nt.links.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .92
    k._bump(nt, b, k._noise(nt, v, 22, 5), .5, .012); k._mats[key] = m; return m

def gold(): return k.metal('#e2a93a', .22, False)
def bronze(): return k.metal('#a9743a', .35, False)
def iron(): return k.metal('#5d5f63', .5, False)
def timber(c='#6b4426'): return k.wood(c)

def masonry(w, h, d=.8, loc=(0, 0, 0), course=.45, block=None, kind='granite', holes=(), seed=1, name='masonry'):
    """Wall of real blocks in running bond, x centred, standing on loc. holes=[(x0, z0, x1, z1)] leaves openings.
    Returns a LIST of courses from the bottom up; give it to build_up() to show it being built, or to k.group()."""
    r = random.Random(seed); m = stone(kind); n = max(1, round(h/course)); ch = h/n; bw = block or course*2; out = []
    for j in range(n):
        A = Acc(); z0 = j*ch; xs = [-w/2]; x = -w/2 + bw*(.5 if j % 2 else 1)*r.uniform(.9, 1.1)
        while x < w/2 - bw*.3: xs.append(x); x += bw*r.uniform(.82, 1.18)
        xs.append(w/2)
        for a, b in zip(xs, xs[1:]):
            seg = [(a, b)]
            for hx0, hz0, hx1, hz1 in holes:
                if z0 + ch*.5 > hz0 and z0 + ch*.5 < hz1: seg = [q for a_, b_ in seg for q in ((a_, min(b_, hx0)), (max(a_, hx1), b_)) if q[1] - q[0] > .02]
            for a_, b_ in seg: A.box(((a_+b_)/2, r.uniform(-.012, .012)*d, z0 + ch/2), (b_ - a_ - .006, d, ch - .006), course*.05, r.random())
        if A.V: out.append(A.obj(m, f'{name}{j}', loc=loc))
    return out

def build_up(courses, t0, t1, drop=.6):
    """Courses (or any list of parts, bottom first) land one after another between t0 and t1."""
    n = len(courses); T = (t1 - t0)/n
    for i, o in enumerate(courses): a = t0 + i*T; k.come_from(o, a, a + max(.12, min(.45, T*1.3)), (0, 0, drop)); k.show(o, max(.001, a))
    return courses

def _merlons(A, x0, x1, y, z, r, w=.8, h=.9, d=.45, gap=.45, M=None, slit=True):
    n = max(1, int((x1 - x0 + gap)/(w + gap))); s = (x1 - x0 - n*w)/max(1, n - 1) if n > 1 else 0
    for i in range(n):
        c = x0 + w/2 + i*(w + s); q = r.random(); g = .05 if slit else 0
        if slit: A.box((c, y, z + h*.12), (w, d, h*.24), 0, q, M); [A.box((c + e*(w/4 + g/2), y, z + h*.5), (w/2 - g, d, h*.52), 0, q, M) for e in (-1, 1)]
        else: A.box((c, y, z + h*.38), (w, d, h*.76), 0, q, M)
        t = 6; A.prism([(c - w/2, z + h*.76)] + [(c - w/2*math.cos(math.pi*i_/t), z + h*.76 + h*.34*math.sin(math.pi*i_/t)) for i_ in range(1, t)] + [(c + w/2, z + h*.76)], d, q, M, y)

# ------------------------------------------------------------ forts
def fort_wall(x0, x1, y=0., h=6., thick=2.4, kind='sandstone', z=0., section=False, seed=2):
    """Curtain wall with a wall-walk and rounded battlements. section=True shows the end cut at x1: two stone faces, rubble core (red-tinted)."""
    r = random.Random(seed); L = x1 - x0; cx = (x0 + x1)/2; f = min(.9, thick*.3); A = Acc(); o = []
    o += masonry(L, h, f, (cx, y - thick/2 + f/2, z), .55, 1.15, kind, seed=seed); o += masonry(L, h, f, (cx, y + thick/2 - f/2, z), .55, 1.15, kind, seed=seed + 1)
    inset = .25 if section else 0
    core = k.box((L - .02 - inset, thick - 2*f + .02, h - .05), (cx - inset/2, y, z + h/2 - .025), stone('mud'), 0); o.append(core)
    if section:
        P = [(x1 - inset + r.uniform(0, .16), y + r.uniform(-1, 1)*(thick/2 - f - .08), z + r.uniform(.05, h - .12)) for _ in range(int(h*(thick - 2*f)*34))]; o.append(k.rocks(P, .115, '#8c2a1c', '#d8513a', seed=seed, name='rubble'))
    A.box((cx, y, z + h + .06), (L, thick + .16, .12), .02, .8); _merlons(A, x0, x1, y - thick/2 + .25, z + h + .12, r); A.box((cx, y + thick/2 - .12, z + h + .32), (L, .24, .5), 0, .5); o.append(A.obj(stone(kind), 'battlements')); return k.group('fort_wall', o, (cx, y, z))

def bastion(loc=(0, 0, 0), r=2.6, h=7.5, kind='sandstone', batter=.14, seed=4):
    """Round tower, wider at its foot so shot glances off."""
    R = random.Random(seed); A = Acc(); x, y, z = loc; n = round(h/.55); ch = h/n; rad = lambda q: r*(1 + batter*(1 - q/h)**1.6)
    for j in range(n):
        c = round(2*math.pi*r/1.15); off = R.random()
        for i in range(c):
            a0, a1 = (2*math.pi*(i + off + e)/c for e in (.004, .996)); z0, z1 = j*ch + .003, (j+1)*ch - .003; ro0, ro1 = rad(z0), rad(z1); ri = r - .75; am = (a0 + a1)/2; P = [(q*math.cos(a), q*math.sin(a), zz) for zz, q in ((z0, ro0), (z1, ro1)) for a in (a0, am, a1)] + [(ri*math.cos(a), ri*math.sin(a), zz) for zz in (z0, z1) for a in (a0, am, a1)]
            A.add(P, [(0, 1, 4, 3), (1, 2, 5, 4), (7, 6, 9, 10), (8, 7, 10, 11), (0, 3, 9, 6), (2, 8, 11, 5), (3, 4, 10, 9), (4, 5, 11, 10), (0, 6, 7, 1), (1, 7, 8, 2)], R.random())
    A.turned([(r + .16, h), (r + .16, h + .14), (.01, h + .14)], 48, .8); c = round(2*math.pi*r/1.25)
    for i in range(c): _merlons(A, -.4, .4, -(r - .2), h + .14, R, M=Matrix.Rotation(2*math.pi*i/c, 4, 'Z'))
    return A.obj(stone(kind), 'bastion', loc=loc)

def _arch(w, h, n=9, pointed=.12):
    """Outline of a pointed arch opening, foot to foot."""
    s = h - w*.55; P = [(-w/2, 0)] + [(-w/2*math.cos(math.pi*i/(2*n)), s + (w*.55)*math.sin(math.pi*i/(2*n))**(1 - pointed)) for i in range(n)]; return P + [(0, h)] + [(-a, b) for a, b in reversed(P)]

def _block_wall_mat(kind, size=.95): c1, c2 = STONES[kind]; return k.tiles(c2, c1, size, 'XZ', True, .5, .92)

def fort_gate(loc=(0, 0, 0), w=3., h=4.4, kind='sandstone', towers=True, spikes=True):
    """Gatehouse with two spiked timber doors. Returns dict: all, doorL, doorR. Open with k.turn(g['doorL'],'Z',[(0,0),(2,95)]) and -95 for doorR."""
    x, y, z = loc; W, H, D = w*2.1, h*1.65, 2.2; op = _arch(w, h); body = k.extrude([(-W/2, 0)] + op + [(W/2, 0), (W/2, H), (-W/2, H)], D, (x, y, z), _block_wall_mat(kind), 'Y', .02); o = [body]; A = Acc(); r = random.Random(3)
    big = [(a*1.0, b) for a, b in op]; out = [(a*1.16, b*1.06) for a, b in op]
    for i in range(len(op) - 1): A.prism([big[i], big[i+1], out[i+1], out[i]], .22, r.random(), Matrix.Translation((0, -D/2 - .05, 0)))
    A.box((0, 0, H + .08), (W + .3, D + .3, .16), .02, .8); _merlons(A, -W/2, W/2, -D/2 + .15, H + .16, r); o.append(A.obj(stone(kind), 'gate_trim', loc=loc))
    if towers: o += [bastion((x + e*(W/2 + 1.7), y + .2, z), 2., H + .6, kind, seed=7 + e) for e in (-1, 1)]
    g = {}
    for n, e in (('doorL', -1), ('doorR', 1)):
        P = [p for p in op if p[0]*e >= -1e-6]; P = [(0, 0)] + P if e < 0 else P + [(0, 0)]; hx = e*w/2
        P = [(-w/2 + .02, 0), *[(a + .02, b) for a, b in op if a < -1e-6][1:], (-.01, h - .03), (-.01, 0)] if e < 0 else [(.01, 0), (.01, h - .03), *[(a - .02, b) for a, b in op if a > 1e-6][:-1], (w/2 - .02, 0)]
        d = [k.extrude([(a - hx, b) for a, b in P], .14, (x + hx, y - .3, z), timber('#5a3820'), 'Y', .01)]; B = Acc()
        for zz in (.35, 1.2, 2.05): B.box((-e*w/4, -.09, zz), (w/2 - .12, .05, .13), .01, .3)
        d.append(B.obj(iron(), 'straps', loc=(x + hx, y - .3, z)))
        if spikes:
            C = Acc(); [C.turned([(.045, 0), (.03, .05), (.003, .24)], 8, .5, Matrix.Translation((-e*(.22 + q*.36), -.1, zz)) @ Matrix.Rotation(math.pi/2, 4, 'X')) for q in range(int((w/2 - .25)/.36) + 1) for zz in (.35, 1.2, 2.05) ]; d.append(C.obj(iron(), 'spikes', True, (x + hx, y - .3, z)))
        g[n] = k.group(n, d, (x + hx, y - .3, z)); o.append(g[n])
    g['all'] = k.group('gate', o, loc); return g

# ------------------------------------------------------------ temples
def _kudu(A, r, depth, shade, M): A.prism([(r*.62, -r*.55), (r, -.1*r), (r*.9, r*.45), (r*.5, r*.85), (0, r*1.35), (-r*.5, r*.85), (-r*.9, r*.45), (-r, -.1*r), (-r*.62, -r*.55)], depth, shade, M)
def _figure(A, h, shade, M, r):
    """Tiny generic standing figure for tower niches; not a particular deity."""
    a = r.uniform(-.15, .15); T = M @ Matrix.Rotation(a, 4, 'Z'); A.turned([(.17*h, 0), (.15*h, .25*h), (.1*h, .48*h), (.15*h, .66*h), (.13*h, .72*h), (.045*h, .75*h)], 8, shade, T); A.turned([(.03*h, .74*h), (.07*h, .79*h), (.07*h, .86*h), (.045*h, .92*h), (.012*h, 1.04*h)], 8, shade, T)
    for e in (-1, 1): q = r.choice((.5, 1.1, 2.3)); A.box((0, 0, -.13*h), (.05*h, .05*h, .28*h), 0, shade, T @ Matrix.Translation((e*.14*h, -.03*h, .68*h)) @ Matrix.Rotation(-e*q, 4, 'Y'))
def _kalasam(A, h, M): A.turned([(.16*h, 0), (.2*h, .05*h), (.08*h, .12*h), (.26*h, .3*h), (.25*h, .42*h), (.08*h, .55*h), (.13*h, .6*h), (.05*h, .68*h), (.07*h, .76*h), (.005*h, 1.*h)], 12, .5, M)

PAINTED = {'body': '#d8b45c', 'trim': '#e9e0c6', 'a': '#2f8f8a', 'b': '#c4503a', 'c': '#3f6fb5', 'fig': '#e3a07e'}
def _tier(C, w, d, z, h, n, nd, r, figures=True):
    """One storey of a south Indian tower: base, body, niches on all four sides, cornice with horseshoe arches."""
    C['body'].box((0, 0, z + h*.45), (w*.9, d*.9, h*.9)); C['trim'].box((0, 0, z + h*.05), (w*.97, d*.97, h*.1), 0, .7); C['trim'].box((0, 0, z + h*.8), (w*1.0, d*1.0, h*.07), 0, .8); C['a'].box((0, 0, z + h*.87), (w*1.03, d*1.03, h*.07), 0, .4); C['trim'].box((0, 0, z + h*.93), (w*.95, d*.95, h*.06), 0, .6)
    for a, L, D, m in ((0, w, d, n), (math.pi, w, d, n), (math.pi/2, d, w, nd), (-math.pi/2, d, w, nd)):
        R = Matrix.Rotation(a, 4, 'Z'); p = L*.92/m
        for i in range(m):
            x = -L*.46 + p*(i + .5); mid = m % 2 and i == m//2; q = p*(.8 if mid else .66); M = R @ Matrix.Translation((x, -D*.45, z + h*.1)); hh = h*(.66 if mid else .58)
            for e in (-1, 1): C['trim'].box((e*q*.42, -h*.05, hh*.4), (q*.13, h*.12, hh*.8), 0, r.uniform(.5, 1), M)
            C['b' if i % 2 else 'c'].box((0, -h*.05, hh*.84), (q*1.06, h*.18, hh*.1), 0, r.random(), M); _kudu(C['b' if i % 2 == 0 else 'a'], q*.3, h*.12, r.random(), M @ Matrix.Translation((0, -h*.05, hh*1.04)))
            C['niche'].box((0, -h*.005, hh*.4), (q*.7, h*.012, hh*.8), 0, .1, M)
            if figures: _figure(C['fig'], hh*.72, r.random(), M @ Matrix.Translation((0, -h*.07, 0)), r)
def _cols(style, kind, colors):
    P = {**PAINTED, **(colors or {})}; dark = k.mat('#2b2420', .95)
    def M(n):
        if n == 'niche': return dark
        if style == 'stone': return stone(kind)
        c = k.hexc(P[n]); h = P[n]; return k.var_mat(_dim(h, .72), _dim(h, 1.1), .75, .25)
    return M
def _dim(h, f): return '#%02x%02x%02x' % tuple(max(0, min(255, int(int(h.lstrip('#')[i:i+2], 16)*f))) for i in (0, 2, 4))

def gopuram(h=14., w=None, tiers=5, loc=(0, 0, 0), style='painted', kind='granite', colors=None, kalasams=5, parts=False, seed=5):
    """Gateway tower: granite base with a doorway, shrinking storeys, barrel roof with a row of metal finials.
    style painted | stone. parts=True returns the list base, tier 1.., roof (use with build_up); otherwise one group."""
    r = random.Random(seed); w = w or h*.62; d = w*.62; hb = h*.24; dw, dh = w*.2, hb*.8; M = _cols(style, kind, colors); out = []; x, y, z = loc
    def C(): return {n: Acc() for n in ('body', 'trim', 'a', 'b', 'c', 'fig', 'niche')}
    def fin(c, name): o = [A.obj(M(n), f'{name}_{n}', loc=loc) for n, A in c.items() if A.V]; return k.group(name, o, loc)
    A = Acc(); st = stone(kind)
    for e in (-1, 1):
        X = e*(w/4 + dw/4); L = w/2 - dw/2
        for q0, q1, g in ((0, .1, 1.06), (.1, .16, 1.0), (.16, .22, 1.04), (.22, .9, .94), (.9, .95, 1.02), (.95, 1., 1.07)): A.box((X + e*L*(g - 1)/2, 0, hb*(q0 + q1)/2), (L*g, d*g, hb*(q1 - q0)), .02, r.random())
        for fy in (-1, 1):
            for i in range(3): px = e*(dw/2 + L*(.12 + .38*i)); A.box((px, fy*d*.48, hb*.56), (w*.028, d*.05, hb*.68), .01, r.random()); A.box((px, fy*d*.485, hb*.87), (w*.055, d*.06, hb*.05), .01, r.random())
    A.box((0, 0, (hb + dh)/2), (dw*1.1, d*.94, hb - dh), .02, .5); [A.box((e*dw*.5, -d*.5, dh/2), (dw*.14, d*.08, dh), .02, .8) for e in (-1, 1)]; A.box((0, -d*.5, dh), (dw*1.25, d*.09, hb*.07), .02, .8); out.append(A.obj(st, 'base', loc=loc))
    H = h*.6; q = .9; hs = [q**i for i in range(tiers)]; s = H/sum(hs); zz = hb
    for i in range(tiers): f = .92 - .4*i/max(1, tiers - 1)*(1 if tiers > 1 else 0); c = C(); _tier(c, w*f, d*f, zz, s*hs[i], max(3, (7 if i < 2 else 5)), 3, r); out.append(fin(c, f'tier{i+1}')); zz += s*hs[i]
    f = .5; W, D = w*f, d*f; R = h - zz - h*.055; c = C(); n = 14; P = [(D*.46, 0), (D*.56, R*.18), (D*.6, R*.38), (D*.52, R*.62), (D*.3, R*.86), (0, R*.98)]; P = P + [(-a, b) for a, b in reversed(P[:-1])]
    Y = Matrix.Translation((0, 0, zz)) @ Matrix.Rotation(math.pi/2, 4, 'Z'); c['a'].prism(P, W*.94, .5, Y)
    for i in range(7): c['trim'].prism([(a*1.035, b*1.03) for a, b in P], W*.025, .7, Y @ Matrix.Translation((0, W*(-.47 + .94*i/6), 0)))
    for e in (-1, 1): _kudu(c['b'], D*.5, W*.05, .5, Matrix.Translation((e*W*.5, 0, zz + R*.36)) @ Matrix.Rotation(math.pi/2, 4, 'Z')); _kudu(c['trim'], D*.33, W*.08, .8, Matrix.Translation((e*W*.5, 0, zz + R*.36)) @ Matrix.Rotation(math.pi/2, 4, 'Z'))
    for e in (-1, 0, 1):
        for fy in (0, math.pi): _kudu(c['b'], D*.24, D*.12, .6, Matrix.Rotation(fy, 4, 'Z') @ Matrix.Translation((e*W*.3, -D*.58, zz + R*.36)))
    roof = fin(c, 'roof'); G = Acc(); [_kalasam(G, h*.085, Matrix.Translation((W*.8*(i/(kalasams - 1) - .5) if kalasams > 1 else 0, 0, zz + R*.94))) for i in range(kalasams)]; k.parent(G.obj(gold(), 'kalasams', True, loc), roof); out.append(roof)
    return out if parts else k.group('gopuram', out, loc)

def vimana(h=16., tiers=9, loc=(0, 0, 0), kind='granite', slim=.46, parts=False, seed=8):
    """Tower over the shrine: tall square base, straight-sided pyramid of storeys, square cap, eight-sided dome, one finial."""
    r = random.Random(seed); w = h*slim; hb = h*.24; st = stone(kind); out = []
    def C(): return {n: Acc() for n in ('body', 'trim', 'a', 'b', 'c', 'fig', 'niche')}
    def fin(c, name): M = _cols('stone', kind, None); return k.group(name, [A.obj(M(n), f'{name}_{n}', loc=loc) for n, A in c.items() if A.V], loc)
    c = C(); c['trim'].box((0, 0, hb*.05), (w*1.12, w*1.12, hb*.1), .02, .6); _tier(c, w, w, hb*.1, hb*.45, 5, 5, r); _tier(c, w*.98, w*.98, hb*.55, hb*.45, 5, 5, r); out.append(fin(c, 'base'))
    H = h*.52; t = H/tiers
    for i in range(tiers): f = .93 - .56*i/(tiers - 1); c = C(); _tier(c, w*f, w*f, hb + i*t, t, max(3, 7 - 2*(i//3)), max(3, 7 - 2*(i//3)), r, False); out.append(fin(c, f'tier{i+1}'))
    z = hb + H; q = w*.4; A = Acc(); A.box((0, 0, z + h*.012), (q, q, h*.024), .02, .7); out.append(A.obj(st, 'capstone', loc=loc)); R = q*.5; B = Acc(); z += h*.024
    B.turned([(R*.78, 0), (R*.78, h*.03), (R*1.0, h*.035), (R*1.08, h*.055), (R*1.05, h*.085), (R*.86, h*.12), (R*.5, h*.147), (R*.16, h*.158)], 8, .6, Matrix.Translation((0, 0, z)), math.pi/8)
    for i in range(4): _kudu(B, R*.42, R*.14, .4, Matrix.Rotation(i*math.pi/2, 4, 'Z') @ Matrix.Translation((0, -R*1.0, z + h*.07)))
    d = B.obj(st, 'dome', loc=loc); G = Acc(); _kalasam(G, h*.075, Matrix.Translation((0, 0, z + h*.153))); k.parent(G.obj(gold(), 'kalasam', True, loc), d); out.append(d)
    return out if parts else k.group('vimana', out, loc)

def pillar(loc=(0, 0, 0), h=3.2, w=.5, kind='granite'):
    """Carved hall pillar: square blocks, eight- and sixteen-sided shafts, spreading bracket on top."""
    A = Acc(); T = lambda z: Matrix.Translation((0, 0, z)); b = lambda z0, z1, s, q: A.box((0, 0, h*(z0+z1)/2), (w*s, w*s, h*(z1-z0)), .015, q)
    b(0, .05, 1.25, .5); b(.05, .27, 1, .7); A.turned([(w*.5, 0), (w*.5, h*.14)], 8, .5, T(h*.27), math.pi/8); b(.41, .53, 1, .65); A.turned([(w*.47, 0), (w*.47, h*.14)], 16, .45, T(h*.53)); b(.67, .8, 1, .7); A.turned([(w*.4, 0), (w*.62, h*.03), (w*.62, h*.05), (w*.42, h*.07)], 16, .6, T(h*.8)); b(.87, .91, 1.1, .7)
    for M in (Matrix.Identity(4), Matrix.Rotation(math.pi/2, 4, 'Z')): A.prism([(-w*.5, h*.9), (w*.5, h*.9), (w*1.25, h*.965), (w*1.25, h), (-w*1.25, h), (-w*1.25, h*.965)], w*.8, .6, M)
    for i in range(4): _kudu(A, w*.3, w*.06, .8, Matrix.Rotation(i*math.pi/2, 4, 'Z') @ Matrix.Translation((0, -w*.51, h*.16)))
    return A.obj(stone(kind), 'pillar', loc=loc)

def hall(nx=4, ny=3, span=2.4, h=3.2, loc=(0, 0, 0), kind='granite', roof=True):
    """Pillared hall standing on a plinth: posts, beams, then flat slabs. Returns dict: plinth, pillars, beams, slabs, all."""
    x, y, z = loc; W, D = (nx - 1)*span, (ny - 1)*span; p = k.group('plinth', masonry(W + 1.8, .6, D + 1.8, (x, y, z), .3, .9, kind), loc); P = []; z += .6; base = pillar((0, 0, 0), h, .48, kind)
    for i in range(nx):
        for j in range(ny): o = base if not P else k._link(bpy.data.objects.new('pillar', base.data)); o.location = (x - W/2 + i*span, y - D/2 + j*span, z); P.append(o)
    r = random.Random(2); A, B = Acc(), Acc(); [A.box((0, -D/2 + j*span, h + .17), (W + 1.2, .42, .34), .02, r.random()) for j in range(ny)]; n = max(2, round((W + 1.4)/.75)); s = (W + 1.4)/n
    [B.box((-W/2 - .7 + s*(i + .5), 0, h + .44), (s - .012, D + 1.5, .2), .02, r.random()) for i in range(n)]; g = {'plinth': p, 'pillars': k.group('pillars', P, loc), 'beams': A.obj(stone(kind), 'beams', loc=(x, y, z))}
    if roof: g['slabs'] = B.obj(stone(kind), 'slabs', loc=(x, y, z))
    g['all'] = k.group('hall', list(g.values()), loc); return g

# ------------------------------------------------------------ building methods
def _at(p): return p.matrix_world.translation.copy() if hasattr(p, 'matrix_world') else Vector(p)
def rope(a, b, sag=.0, r=.018, color='#a98755'):
    """Rope between two points; pass objects (or person.j['wrR']) and it follows them. sag in metres."""
    P = lambda: [_at(a).lerp(_at(b), i/10) - Vector((0, 0, sag*4*(i/10)*(1 - i/10))) for i in range(11)]; bpy.context.view_layer.update(); o = k.sweep(P(), r, k.cloth(color), 8, name='rope', smooth=False)
    def f(t):
        bpy.context.view_layer.update()
        for q, c in zip(o.data.splines[0].points, P()): q.co = (*c, 1)
    if hasattr(a, 'matrix_world') or hasattr(b, 'matrix_world'): k.on_frame(f)
    return o

def on_rollers(size=(1.6, 1.0, .9), start=(-2, 0, 0), to=(2, 0, 0), t0=0., t1=3., r=.11, kind='granite', sledge=True, n=6):
    """Stone block hauled over log rollers. The logs turn and travel at HALF the block's speed, as real ones do. Logs lie waiting along the way, roll while the load is on them and stay where it leaves them.
    Returns the moving group; tie ropes to it."""
    a, b = Vector(start), Vector(to); d = (b - a).normalized(); yaw = math.atan2(d.y, d.x); L, W, H = size; z = 2*r; A = Acc(); A.box((0, 0, z + (.14 if sledge else 0) + H/2), size, .04, .7); o = [A.obj(stone(kind), 'block')]
    if sledge: B = Acc(); [B.box((0, e*W*.36, z + .07), (L*1.25, .14, .14), .02, .5) for e in (-1, 1)]; o.append(B.obj(stone('timber', .1), 'sledge')); o += [k.boxes([((e*L*.3, 0, z + .14 + H/2), (.05, W + .04, H + .04))], k.cloth('#a98755')) for e in (-1, 1)]
    g = k.group('load', o); g.rotation_euler[2] = yaw; D = (b - a).length; half = L*(.625 if sledge else .5); gap = 4*half/n; logs = []      # gap between waiting logs; under the load it halves
    for i in range(n + int(D/gap) + 1): c = k.cyl(r, W*1.5, (0, 0, 0), timber('#7a5230'), 'Y', .01, seg=20); c.rotation_mode = 'XYZ'; e = k.empty('log'); c.parent = e; logs.append((e, c, -3*half + (i + .5)*gap))
    def f(t):
        u = max(0, min(1, (t - t0)/(t1 - t0))); u = u*u*(3 - 2*u); s = D*u; g.location = a + d*s
        for e, c, x in logs: go = max(0, min(2*half, (s - x + half)/2)); e.location = a + d*(x + go) + Vector((0, 0, r)); e.rotation_euler = (0, 0, yaw); c.rotation_euler = (0, go/r, 0)
    f(0); k.on_frame(f); return g

def ramp(length=12., h=3., width=3., loc=(0, 0, 0), kind='mud'):
    """Earth ramp rising towards +X from loc, sleepers across the track."""
    A = Acc(); A.add([(0, -width/2 - .1, 0), (length, -width/2 - h*.35, 0), (length, width/2 + h*.35, 0), (0, width/2 + .1, 0), (length, -width/2, h), (length, width/2, h)], [(0, 3, 2, 1), (0, 1, 4), (3, 5, 2), (1, 2, 5, 4), (0, 4, 5, 3)], .6); a = math.atan2(h, length); B = Acc(); n = int(length/.7)
    [B.box((0, 0, 0), (.16, width*.8, .1), .01, random.Random(i).random(), Matrix.Translation((length*(i + .5)/n, 0, h*(i + .5)/n + .02)) @ Matrix.Rotation(-a, 4, 'Y')) for i in range(n)]
    return k.group('ramp', [A.obj(k.soil('#a8713f'), 'earth', loc=loc), B.obj(stone('timber', .1), 'sleepers', loc=loc)], loc)

def scaffold(w=5., h=5., d=1.1, loc=(0, 0, 0), step=1.5, planks=True):
    """Tied bamboo scaffold; place it just in front of a wall."""
    A, B, C = Acc(), Acc(), Acc(); r = random.Random(4); n = max(1, round(w/step)); m = max(1, round(h/step)); m1 = k.var_mat('#a07c3a', '#cfae62', .6, .2)
    def pole(p, q, R=.04): p, q = Vector(p), Vector(q); v = q - p; A.turned([(R, 0), (R*.85, v.length)], 8, r.random(), Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(v).to_matrix().to_4x4())
    for i in range(n + 1):
        x = -w/2 + w*i/n
        for y in (-d/2, d/2): pole((x + r.uniform(-.04, .04), y, 0), (x, y, h + r.uniform(.2, .7)))
        for j in range(1, m + 1): pole((x + .06, -d/2 - .3, h*j/m - .1), (x + .06, d/2 + .2, h*j/m - .1)); [C.turned([(.065, -.05), (.07, 0), (.065, .05)], 8, .5, Matrix.Translation((x, y, h*j/m - .06))) for y in (-d/2, d/2)]
    for j in range(1, m + 1): [pole((-w/2 - .3, y - .06, h*j/m - .04), (w/2 + .3, y - .06, h*j/m + r.uniform(-.05, .05))) for y in (-d/2, d/2)]
    pole((-w/2, -d/2 - .08, 0), (w/2, -d/2 - .08, h))
    if planks: [B.box((0, -d/2 + .16 + i*.3, h*j/m + .03), (w*.98, .24, .05), .005, r.random()) for j in range(1, m + 1) for i in range(int((d - .1)/.3))]
    return k.group('scaffold', [A.obj(m1, 'poles', True, loc), C.obj(k.cloth('#8a6a3c'), 'ties', True, loc)] + ([B.obj(stone('timber', .1), 'planks', loc=loc)] if planks else []), loc)

def shear_legs(h=5., loc=(0, 0, 0), load=(.9, .7, .6), kind='granite'):
    """Three-pole hoist with a pulley. Returns dict: all, load, lift(t0, t1, dz) which raises the stone and turns the pulley to match."""
    x, y, z = loc; top = Vector((x, y, z + h)); A = Acc(); r = .16; m = stone('timber', .1)
    for a in (.5, 2.6, 4.71): p = Vector((x + math.cos(a)*h*.36, y + math.sin(a)*h*.36, z)); v = (top + (top - p)*.06) - p; A.turned([(.085, 0), (.06, v.length)], 12, .6, Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(v).to_matrix().to_4x4())
    P = top - Vector((0, 0, .55)); w = k.lathe([(.02, -.05), (r, -.05), (r - .03, -.02), (r - .03, .02), (r, .05), (.02, .05)], P, timber('#8a5a34'), 'Y', closed=True); hol = k.boxes([((r*.55, -.052, 0), (.05, .01, .05)), ((-r*.55, -.052, 0), (.05, .01, .05))], iron(), 0, 'mark', P); k.parent(hol, w); B = Acc(); B.box((0, 0, 0), load, .03, .7); L = Vector((P.x - r + .03, y, z + load[2]/2)); s = B.obj(stone(kind), 'load', loc=L); eye = k.empty('eye', L + Vector((0, 0, load[2]/2))); k.parent(eye, s); c = k.cloth('#a98755'); sl = k.boxes([((0, 0, 0), (.05, load[1] + .03, load[2] + .03))], c, 0, 'sling', L); k.parent(sl, s)
    rope(eye, P + Vector((-r + .03, 0, 0)), 0, .022); hand = k.empty('hand', (x + h*.42, y - .1, z + 1.0)); rope(P + Vector((r - .03, 0, 0)), hand, 0, .022); lash = k.ring(.1, .035, top - Vector((0, 0, .02)), c); hook = k.sweep([top - Vector((0, 0, .02)), P + Vector((0, 0, .02))], .025, c)
    def lift(t0, t1, dz): k.move(s, t0, t1, (0, 0, dz)); k.turn(w, 'Y', [(t0, 0), (t1, math.degrees(dz/(r - .03)))])
    return {'all': k.group('hoist', [A.obj(m, 'legs', True), lash, hook]), 'load': s, 'pulley': w, 'hand': hand, 'lift': lift}

def torch(loc=(0, 0, 0), h=1.6, light=25., stand=True):
    """Flaming torch or, with stand=False, just the flame and its light (oil lamp)."""
    x, y, z = loc; o = [k.cyl(.03, h, (x, y, z + h/2), timber()), k.cyl(.06, .16, (x, y, z + h), k.cloth('#3a2a1c'))] if stand else []; zz = z + (h + .06 if stand else 0); s = 1 if stand else .35; F = [k.lathe([(.055*s*q, 0), (.07*s*q, .07*s), (.035*s*q, .2*s*q), (.002, .32*s*q)], (x, y, zz), k.glow(c, g), seg=16) for q, c, g in ((1, '#ff7a1a', 1.6), (.6, '#ffd98a', 2.4))]
    l = bpy.data.lights.new('fire', 'POINT'); l.color = (1, .55, .22); l.energy = light; l.shadow_soft_size = .1; b = k._link(bpy.data.objects.new('fire', l)); b.location = (x, y - .12*s, zz + .2*s); ph = x*7 + y*3
    def f(t):
        q = 1 + .12*math.sin(t*17 + ph) + .08*math.sin(t*29 + ph*2); l.energy = light*q
        for i, e in enumerate(F): e.scale = (1 + .08*math.sin(t*23 + ph), 1, q); e.rotation_euler = (.07*math.sin(t*11 + ph), .09*math.sin(t*9 + i + ph), 0)
    k.on_frame(f); return o + F

# ------------------------------------------------------------ looping shapes (flags, animals, crowds)
def _cycle(o, shapes, t0, t1, period, phase=0.):
    """Loop o through vertex arrays, blended smoothly. Plays from t0 to t1, holds afterwards."""
    n = len(shapes); o.shape_key_add(name='Basis'); B = []
    for i, V in enumerate(shapes): b = o.shape_key_add(name=f'p{i}'); b.data.foreach_set('co', np.asarray(V, 'f').ravel()); b.value = 0; b.slider_max = 1; B.append(b.name)
    K = o.data.shape_keys; tt = max(0, t1 - t0); m = max(1, math.ceil(tt/period*n)); T = [t0 + period/n*j for j in range(m + 1)]
    for i, b in enumerate(B):
        keys = [(t, 1. if (j + round(phase*n)) % n == i else 0.) for j, t in enumerate(T)]; keep = [q for j, q in enumerate(keys) if q[1] or (j and keys[j-1][1]) or (j + 1 < len(keys) and keys[j+1][1]) or j in (0, len(keys) - 1)]; k.key(K, f'key_blocks["{b}"].value', keep, 'linear')
    return o

def flag(loc=(0, 0, 0), h=4., size=(1.6, .9), color='#c8401f', border='#f0c040', swallow=False, pole=True):
    """Waving flag. Use plain colours; draw a real emblem only after checking it."""
    nx, nz = 24, 10; W, H = size; x, y, z = loc
    def S(p): return [((i/nx)*W*(1 - (.28*(1 - abs(2*j/nz - 1)) if swallow else 0)*(i/nx)), .16*(i/nx)**.8*math.sin(5.5*i/nx - p), h - H + H*j/nz - .1*(i/nx)**2 + .02*math.sin(7*i/nx - p)) for j in range(nz + 1) for i in range(nx + 1)]
    F = [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(nz) for i in range(nx)]; o = k._obj('flag', S(0), F, k.cloth(color), False, loc=loc); o.data.materials.append(k.cloth(border))
    for p in o.data.polygons: i, j = p.index % nx, p.index//nx; p.material_index = 1 if j in (0, nz - 1) or i >= nx - 2 else 0
    o.data.shade_smooth(); _cycle(o, [S(2*math.pi*i/8) for i in range(8)], 0, k._cam.get('dur', 4), 1.1); out = [o]
    if pole: out += [k.cyl(.035, h + .15, (x, y, z + h/2 + .05), timber()), k.ball(.06, (x, y, z + h + .15), gold())]
    return k.group('flagpole', out, loc)

# ------------------------------------------------------------ ships
def _hullshape(L, W, D, H):
    def at(u):
        a = abs(u); b = W/2*max(.03, 1 - a**2.7); zk = -D*(1 - .85*a**5); zs = H*(1 + (.5 if u > 0 else .42)*a**2.4); p = .36 + .5*a**3; return b, zk, zs, p
    def half(u, z): b, zk, zs, p = at(u); v = max(0, min(1, (z - zk)/(zs - zk))); return b*v**p
    return at, half
def _plankmat(c='#7a4a28'):
    key = ('plank', c)
    if key in k._mats: return k._mats[key]
    m, nt, b = k._newmat('plank'); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'plank'; n = k._noise(nt, k._coord(nt, (1.2, 14, 14)), 1.5, 6, .7); base = k._ramp(nt, a.outputs['Fac'], [(0, k.hexc('#120a06')), (.08, k.hexc(_dim(c, .6))), (1, k.hexc(_dim(c, 1.35)))]); g = k._ramp(nt, n, [(.3, (.6,)*3 + (1,)), (.65, (1,)*4)])
    q = nt.nodes.new('ShaderNodeMixRGB'); q.blend_type = 'MULTIPLY'; q.inputs[0].default_value = 1; nt.links.new(base, q.inputs[1]); nt.links.new(g, q.inputs[2]); nt.links.new(q.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = .62; k._bump(nt, b, n, .2, .01); k._mats[key] = m; return m

def ship(L=14., W=4., depth=1.5, side=1.3, masts=2, rig='lateen', cut=False, loc=(0, 0, 0), color='#7a4a28', sail='#e8dcc0', cargo=True):
    """Wooden sailing ship, bow +X, waterline at loc.z. rig lateen | square. cut=True removes the near half: ribs, decks, cargo inside.
    Returns dict: all, hull, ribs, decks, masts, sails, cargo. Rock it with bob(g['all'])."""
    at, half = _hullshape(L, W, depth, side); th = .1; NU, NV = 72, 22; V, F, C = [], [], []; r = random.Random(3); us = [-1 + 2*i/NU for i in range(NU + 1)]; X = lambda u: u*L/2 + (.35*side*max(0, abs(u) - .8)*(1 if u > 0 else -1))
    vs = [(i/NV)**1.7 for i in range(NV + 1)]; m = 4*(NV + 1) - 2
    for u in us:
        b, zk, zs, p = at(u); out = [(b*v**p, zk + (zs - zk)*v) for v in vs]; inn = [(max(.004 + .002*j, y - th), min(zs, max(z, zk + th*1.6 + .01*j))) for j, (y, z) in enumerate(out)]; ring = out + [(y, z) for y, z in reversed(inn)] if cut else [(-y, z) for y, z in reversed(out[1:])] + out + [(y, z) for y, z in reversed(inn)] + [(-y, z) for y, z in inn[1:]]
        if cut: ring[-1] = (0., ring[-1][1])
        V += [(X(u), y, z) for y, z in ring]; m = len(ring)
    shade = {}
    for i in range(NU):
        for j in range(m): F.append((i*m + j, (i+1)*m + j, (i+1)*m + (j+1) % m, i*m + (j+1) % m)); s = (j//2, (i + 9*(j//2 % 3))//18); shade.setdefault(s, r.uniform(.2, 1)); C.append(0. if (i + 9*(j//2 % 3)) % 18 == 0 and False else shade[s])
    F += [tuple(range(m)), tuple(range(NU*m, NU*m + m))]; C += [.4, .4]
    hull = k._obj('hull', V, F, _plankmat(color), True, 50)
    if cut:
        hull.data.materials.append(k.section_mat())
        for p in hull.data.polygons: p.material_index = 1 if max(abs(hull.data.vertices[i].co.y) for i in p.vertices) < .002 else 0
    hull.data.attributes.new('plank', 'FLOAT', 'FACE').data.foreach_set('value', np.array(C, 'f')); tim = stone('timber', .1)
    seams = Acc()                                                              # dark caulked seams and a rubbing strake follow the hull lines
    def strip(v0, dz, out_, sh, A):
        for e in (-1, 1):
            P = []
            for u in us[1:-1]:
                b, zk, zs, p = at(u); z = zk + (zs - zk)*v0; y = b*v0**p; P += [(X(u), e*(y - .03), z - dz), (X(u), e*(y + out_), z - dz), (X(u), e*(y + out_), z + dz), (X(u), e*(y - .03), z + dz)]
            n = len(P)//4; A.add(P, [(0, 1, 2, 3), (4*n-4, 4*n-3, 4*n-2, 4*n-1)] + [(4*i + a, 4*i + 4 + a, 4*i + 4 + (a+1) % 4, 4*i + (a+1) % 4) for i in range(n-1) for a in range(4)], sh)
    [strip(v, .008, .004, 0, seams) for v in vs[4:-1:2]]; trim = Acc(); strip(.985, .055, .06, .9, trim); strip(vs[-4], .05, .05, .3, trim); sm = seams.obj(k.mat('#1d120b', .9), 'seams'); tr = trim.obj(tim, 'wales')
    ribs = Acc(); nr = int(L/.55)
    for i in range(1, nr):
        u = -1 + 2*i/nr; b, zk, zs, p = at(u)
        if b < .35: continue
        for e in (-1, 1):
            Q = [(b*v**p, zk + (zs - zk)*v) for v in [(q/12)**1.6 for q in range(13)]]; P = []
            for y, z in Q: P += [(X(u) - .05, e*max(.0, y - th + .02), max(z, zk + th)), (X(u) + .05, e*max(.0, y - th + .02), max(z, zk + th)), (X(u) + .05, e*max(0, y - th - .1), max(z, zk + th) + .1*(1 - y/b)), (X(u) - .05, e*max(0, y - th - .1), max(z, zk + th) + .1*(1 - y/b))]
            n = len(P)//4; ribs.add(P, [(0, 1, 2, 3), (4*n-4, 4*n-3, 4*n-2, 4*n-1)] + [(4*q + a, 4*q + 4 + a, 4*q + 4 + (a+1) % 4, 4*q + (a+1) % 4) for q in range(n-1) for a in range(4)], r.random())
    rb = ribs.obj(tim, 'ribs'); decks = []
    for zd, lim in ((side*.62, .97), (-depth*.45, .9)):
        U = [u for u in us if abs(u) <= lim and half(u, zd) > .15]; P = [(X(u), half(u, zd) - th*.6) for u in U]; decks.append(k.extrude([(x, -y) for x, y in P] + [(x, y) for x, y in reversed(P)], .08, (0, 0, zd), k.tiles('#a5794c', '#3a2414', 2.4, 'XY', True, .09, .7), 'Z', 0, 'deck'))
    kl = Acc(); kl.box((0, 0, -depth - .06), (L*.84, .2, .3), .02, .3); keel = kl.obj(tim, 'keel'); solid = [*decks, keel]
    if cut:
        solid = k.cutaway(solid, (L*2, W*2, 20), (0, -W, 0)); decks, keel = solid[:-1], solid[-1]
        for o in (sm, tr, rb):                                                # thin parts: simply drop the near side
            import bmesh; bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y < .01], context='VERTS'); bm.to_mesh(o.data); bm.free()
    SV, SF, sn = [], [], 2*NV + 1                                               # closed outer shape, used by cut_sea
    for u in us: b, zk, zs, p = at(u); q = [(b*v**p, zk + (zs - zk)*v) for v in vs]; SV += [(X(u), -y, a) for y, a in reversed(q[1:])] + [(X(u), y, a) for y, a in q]
    for i in range(NU): SF += [(i*sn + j, (i+1)*sn + j, (i+1)*sn + (j+1) % sn, i*sn + (j+1) % sn) for j in range(sn)]
    SF += [tuple(range(sn)), tuple(range(NU*sn, NU*sn + sn))]
    g = {'solid': (SV, SF), 'hull': k.group('hull', [hull, sm, tr, keel]), 'ribs': rb, 'decks': k.group('decks', decks)}; ms, sl = [], []; T = timber('#8a6038'); sc = k.cloth(sail); rc = k.cloth('#5a452c')
    for i in range(masts):
        x = L*(.06 if masts == 1 else -.26 + .52*i/(masts - 1)); h = L*(.62 if i == masts - 1 or masts == 1 else .5); z0 = side*.62; ms += [k.cyl(L*.011, h + depth, (x, 0, z0 + h/2 - depth/2), T, r2=L*.007, seg=20)]; tp = Vector((x, 0, z0 + h))
        if rig == 'square':
            for f0, f1, w in ((.3, .62, W*1.25), (.66, .9, W*.95)):
                n = 14; Z0, Z1 = z0 + h*f0, z0 + h*f1; P = [(x + .12 + .9*(f1 - f0)*h*.28*math.sin(math.pi*min(1, .15 + .85*(1 - b/n)))*math.cos((a/n - .5)*2.6), (a/n - .5)*w*(1.08 - .1*b/n), Z0 + (Z1 - Z0)*b/n + .1*math.cos((a/n - .5)*math.pi)*(b == 0)) for b in range(n + 1) for a in range(n + 1)]
                sl.append(k._obj('sail', P, [(b*(n+1)+a, b*(n+1)+a+1, (b+1)*(n+1)+a+1, (b+1)*(n+1)+a) for b in range(n) for a in range(n)], sc, True, 80)); ms.append(k.cyl(.045, w*1.06, (x + .1, 0, Z1), T, 'Y', seg=14))
        else:
            A0, A1 = Vector((x + L*.2, .0, z0 + h*.14)), Vector((x - L*.13, 0, z0 + h*1.12)); C0 = Vector((x - L*.2, 0, z0 + h*.2)); n = 16; P = []; F_ = []; ix = {}
            for a in range(n + 1):
                for b in range(n + 1 - a): u, v = a/n, b/n; w = 1 - u - v; ix[a, b] = len(P); q = A0*w + A1*u + C0*v; P.append(q + Vector((.05, .08 + 5*L*.06*u*v*w*2 + L*.05*math.sin(math.pi*v)*(1 - v)*w, 0)))
            for a in range(n):
                for b in range(n - a): F_.append((ix[a, b], ix[a+1, b], ix[a, b+1])); F_ += [(ix[a+1, b], ix[a+1, b+1], ix[a, b+1])] if a + b < n - 1 else []
            sl.append(k._obj('sail', P, F_, sc, True, 80)); d = (A1 - A0); ms.append(k.sweep([A0 - d*.03, A1 + d*.03], .05, T, smooth=False)); ms.append(k.sweep([C0, (x - L*.24, .3, side*.9)], .012, rc))
        ms += [k.sweep([tp - Vector((0, 0, .2)), (x + dx, e*half(x/(L/2), side*.9)*.98, side*1.02)], .013, rc) for e in ((1,) if cut else (-1, 1)) for dx in (-.7, -.2, .3)]
    ms.append(k.sweep([(X(.97), 0, side*1.3), (X(1) + L*.1, 0, side*1.75)], .06, T, smooth=False)); g['masts'] = k.group('masts', ms); g['sails'] = k.group('sails', sl)
    if cargo:
        S, J = Acc(), Acc(); zc = -depth*.45 + .04
        for i in range(int(L*.9)):
            x = r.uniform(-.55, .55)*L/2; y = r.uniform(.25 if cut else -.6, .75)*(half(x*2/L, zc) - .4)
            if i % 2: S.turned([(.05, 0), (.24, .06), (.27, .25), (.2, .46), (.07, .52), (.1, .58), (.02, .58)], 14, r.random(), Matrix.Translation((x, y, zc)))
            else: J.turned([(.1, 0), (.22, .16), (.24, .34), (.13, .5), (.09, .54), (.13, .6), (.1, .6)], 16, r.random(), Matrix.Translation((x, y, zc)))
        g['cargo'] = k.group('cargo', [S.obj(k.var_mat('#a08555', '#cbb27c', .9, .4), 'sacks', True), J.obj(k.var_mat('#8a4226', '#bf6a40', .7, .2), 'jars', True)])
    g['all'] = k.group('ship', [v for n, v in g.items() if n != 'solid']); g['all'].location = loc; return g

def sea(z=0., color='#1f6f8c', size=120., speed=.25, choppy=1.):
    """Rolling sea surface that keeps moving. Not see-through: for a view below the waterline use cut_sea()."""
    m, nt, b = k._newmat('sea'); v = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.1, 2.2, 1); nt.links.new(v.outputs['Object'], mp.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = .55; n.inputs['Detail'].default_value = 6; nt.links.new(mp.outputs[0], n.inputs['Vector'])
    nt.links.new(k._ramp(nt, n.outputs[0], [(.3, k.hexc(_dim(color, .8))), (.6, k.hexc(color)), (.72, k.hexc(_dim(color, 1.5))), (.8, k.hexc('#e8f4f2'))]), b.inputs['Base Color']); b.inputs['Roughness'].default_value = .32; b.inputs['Specular IOR Level'].default_value = .3; k._bump(nt, b, n.outputs[0], .7*choppy, .3); k.key(nt, f'nodes["{n.name}"].inputs[{list(n.inputs).index(n.inputs["W"])}].default_value', [(0, 0.), (30, 30*speed)], 'linear'); return k.ground(m, size, z)
def cut_sea(ship=None, x0=-14, x1=14, z=0., depth=3., back=14., color='#2c86a8'):
    """Block of water sliced along the ship's centre line, so ship(cut=True) shows how deep it sits. Pass the ship's dict: its shape is taken out of the water."""
    c = Vector(ship['all'].location) if ship else Vector((0, 0, z)); w = k.box((x1 - x0, back, depth), ((x0 + x1)/2, c.y + back/2 + .06, z - depth/2), k.mat(color, .25, 0, .25, .5, .25), 0)
    if ship:
        V, F = ship['solid']; h = k._obj('hole', V, F, None, False, loc=c); b = w.modifiers.new('hole', 'BOOLEAN'); b.object = h; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; w = k.bake(w); bpy.data.objects.remove(h)
    return w
def bob(g, amp=.12, roll=3., period=3.4):
    """Gentle heave, pitch and roll."""
    b = Vector(g.location); e = Vector(g.rotation_euler)
    def f(t): w = 2*math.pi*t/period; g.location = b + Vector((0, 0, amp*math.sin(w))); g.rotation_euler = (e.x + math.radians(roll)*math.sin(w*.8 + 1), e.y + math.radians(roll*.5)*math.sin(w + 1.6), e.z)
    k.on_frame(f); return g

def sewn_planks(n=2, L=1.6, loc=(0, 0, 0), stitches=9, t0=None, t1=None):
    """Close-up of sewn planking (Indian Ocean ships were stitched with coir rope, without nails): holes, padding strip, cross stitches.
    With t0, t1 the stitches appear one by one. Returns dict: planks, padding, stitches (list)."""
    w, th = .26, .05; x, y, z = loc; P = Acc(); r = random.Random(1); [P.box((0, 0, w*(i + .5)), (L, th, w - .004), .006, r.random()) for i in range(n)]; pl = P.obj(stone('timber', .1), 'planks', loc=loc); c = k.cloth('#b99a63'); pads, st = [], []; dx = L/stitches
    for i in range(1, n):
        pads.append(k.sweep([(x - L/2 + .02, y - th/2 - .012, z + w*i), (x + L/2 - .02, y - th/2 - .012, z + w*i)], .02, k.cloth('#7d6238'), smooth=False))
        for j in range(stitches):
            a = x - L/2 + dx*(j + .5); o = [k.sweep([(a + s*dx*.36, y, z + w*i - .055), (a + s*dx*.34, y - th/2 - .012, z + w*i - .05), (a, y - th/2 - .043, z + w*i), (a - s*dx*.34, y - th/2 - .012, z + w*i + .05), (a - s*dx*.36, y, z + w*i + .055)], .008, c) for s in (-1, 1)]; g = k.group('stitch', o, (a, y, z + w*i)); st.append(g)
            if t0 is not None: k.pop(g, t0 + (t1 - t0)*len(st)/((n-1)*stitches + 1), .15)
    H = Acc(); [H.turned([(.012, -th/2 - .002), (.012, th/2 + .002)], 10, 0, Matrix.Translation((-L/2 + dx*(j + .5) + s*dx*.36, 0, w*i + e*.055)) @ Matrix.Rotation(math.pi/2, 4, 'X')) for i in range(1, n) for j in range(stitches) for s in (-1, 1) for e in (-1, 1)]; ho = H.obj(k.mat('#120b07', 1), 'holes', loc=loc); return {'planks': k.group('planks', [pl, ho]), 'padding': pads, 'stitches': st}

# ------------------------------------------------------------ weapons
def cannon(L=2.4, bore=.075, loc=(0, 0, 0), cut=False, metal_='bronze', wheels=True, elevation=6., loaded=True):
    """Muzzle-loading gun pointing to +X. cut=True opens the near side to show powder, wad and ball.
    Returns dict: all, barrel, ball, powder, carriage. Fire it with fire(g, t)."""
    M = {'bronze': bronze, 'iron': iron}[metal_](); R = bore*2.1; z = .78 if wheels else .4; B = L*.92
    pr = [(0, 0), (R*.35, -.02), (R*.42, -.12), (R*.25, -.17), (R*.3, -.2), (R*.95, 0), (R*1.12, .02), (R*1.12, .09), (R, .11), (R*.96, B*.38), (R*1.05, B*.385), (R*1.05, B*.42), (R*.86, B*.43), (R*.72, B*.9), (R*.92, B*.96), (R*.95, B), (bore, B), (bore, L*.13), (0, L*.12)][1:]
    pr = [(.0, -.21), (R*.3, -.2), (R*.42, -.12), (R*.3, -.05), (R*.95, 0)] + pr[5:]; b = k.lathe(pr, (0, 0, 0), M, 'X', 64, 0, 'barrel'); o = [b]; g = {}
    if cut: o = k.cutaway(b, (L*2, R*4, R*4), (L*.4, -R*2, 0))
    y = .004 if cut else 0; pw = Acc(); g['ball'] = k.ball(bore*.93, (L*.13 + bore*3.4, y, 0), iron()); g['powder'] = k.cyl(bore*.95, bore*2, (L*.13 + bore*1.02, 0, 0), k.mat('#17150f', 1, 0, .5, 40, .8), 'X', .004); wad = k.cyl(bore*.95, bore*.35, (L*.13 + bore*2.25, 0, 0), k.cloth('#c8b48a'), 'X', .004)
    if cut: g['powder'], wad = k.cutaway([g['powder'], wad], (2, 1, 1), (0, -.5, 0), '#2a261d')
    if not loaded: [k.show(q, 98) for q in (g['ball'], g['powder'], wad)]
    o += [k.cyl(R*.3, R*3, (B*.4, 0, -R*.2), M, 'Y')] if not cut else [k.cyl(R*.3, R*1.4, (B*.4, R*1.4, -R*.2), M, 'Y')]
    g['barrel'] = k.group('barrel', o + [g['powder'], wad, g['ball']], (B*.4, 0, -R*.2)); T = stone('timber', .1); C = Acc(); near = () if cut else (-1,); zz = z - R*.2
    for e in (*near, 1): C.prism([(-1.35, -zz), (-1.15, -zz), (.05, -.16), (.3, -.12), (.3, .02), (.06, .06), (-.35, .02)], .08, .6, Matrix.Translation((B*.4, e*R*1.35, 0)))
    C.box((B*.4 - .35, R*.7 if cut else 0, -.2), (.12, R*(1.3 if cut else 2.6), .1), .01, .4); car = [C.obj(T, 'cheeks')]; ws = []
    if wheels:
        for e in (*near, 1): w = wheel(.52, .08, (B*.4 + .05, e*(R*1.35 + .13), -.52 + (.78 - .52) - zz + .52 - .0)); w.location.z = .52 - z + R*.0; ws.append(w)
        car.append(k.cyl(.04, R*(1.8 if cut else 3.6) + .1, (B*.4 + .05, R*.9 if cut else 0, .52 - z), T, 'Y'))
    g['carriage'] = k.group('carriage', car + ws, (B*.4, 0, 0)); g['wheels'] = ws; g['barrel'].rotation_euler[1] = -math.radians(elevation); g['all'] = k.group('cannon', [g['barrel'], g['carriage']]); g['all'].location = Vector(loc) + Vector((0, 0, z)); g['muzzle'] = k.empty('muzzle', (B, 0, 0)); g['muzzle'].parent = b if not cut else o[0]; g['L'] = L; g['bore'] = bore; g['elev'] = elevation; return g

def fire(g, t, speed=26., smoke=True, recoil=.5):
    """Flash, ball on a true arc, smoke, recoil. speed is slowed for the eye; real shot is far too fast to follow."""
    a = math.radians(g['elev']); k.key(g['all'], 'location', [(t, g['all'].location.copy()), (t + .12, g['all'].location + Vector((-recoil, 0, 0)))], 'expo'); [k.turn(w, 'Y', [(t, 0), (t + .12, -math.degrees(recoil/.52))], 'expo') for w in g['wheels']]
    bpy.context.view_layer.update(); mz = g['muzzle'].matrix_world.translation.copy(); d = Vector((math.cos(a), 0, math.sin(a))); inner = Vector(g['ball'].location); T0 = g['L']*.8/speed; b = k._link(bpy.data.objects.new('shot', g['ball'].data)); b.scale = g['ball'].scale; g['shot'] = b; b.hide_render = True; k.show(g['ball'], None, t); k.show(g['powder'], None, t); A = Acc(); q = random.Random(5); K = g['bore']/.075
    for i in range(15): c = i == 0; h = q.uniform(.35, .7)*(1.5 if c else 1)*K; A.turned([(.05*K, 0), (.085*K, h*.3), (.004, h)], 7, .5, Vector((0, 0, 1)).rotation_difference((d + Vector([q.gauss(0, 0 if c else .34) for _ in range(3)])).normalized()).to_matrix().to_4x4())
    fl = A.obj(k.glow('#ff8f22', 1.1), 'flash', True, mz); k.show(fl, t + T0, t + T0 + .09)
    l = bpy.data.lights.new('flash', 'POINT'); l.color = (1, .7, .35); lo = k._link(bpy.data.objects.new('flash', l)); lo.location = mz + d*.4; k.key(l, 'energy', [(0, 0.), (t + T0 - .02, 0.), (t + T0 + .02, 900.), (t + T0 + .16, 0.)], 'linear')
    def f(q):
        u = q - t; b.hide_render = u < 0
        if u >= 0: s = u*speed - g['L']*.8; h = max(0, u - T0); b.location = mz + d*s - Vector((0, 0, 4.905*h*h))
    k.on_frame(f)
    if smoke: k.puffs(mz, d, t + T0, t + T0 + .35, 26, 2.2, (.12, .85), 2.4, .22, '#efeae0', 1.); k.puffs(mz, (d.x, 0, .5), t + T0, t + T0 + .25, 14, 1.6, (.1, .6), 1., .4, '#dcd5c8', .9)
    return b

def wheel(r=.5, w=.08, loc=(0, 0, 0), spokes=12, solid=False, color='#6b4426'):
    """Cart wheel in the XZ plane, hub at loc."""
    T = timber(color); o = [k.lathe([(r*.9 - .03, -w/2), (r - .012, -w/2), (r - .012, w/2), (r*.9 - .03, w/2)], loc, T, 'Y', closed=True), k.lathe([(r - .014, -w/2 - .003), (r, -w/2 - .003), (r, w/2 + .003), (r - .014, w/2 + .003)], loc, iron(), 'Y', closed=True), k.cyl(r*.17, w*2, loc, T, 'Y')]
    if solid: o.append(k.cyl(r*.92, w*.8, loc, T, 'Y'))
    else: A = Acc(); [A.box((0, 0, r*.48), (r*.075, w*.55, r*.84), 0, .5, Matrix.Rotation(2*math.pi*i/spokes, 4, 'Y')) for i in range(spokes)]; o.append(A.obj(stone('timber', .1), 'spokes', loc=loc))
    return k.group('wheel', o, loc)

def trebuchet(loc=(0, 0, 0), h=3.6, arm=5.6):
    """Counterweight stone thrower, throws towards +X. Returns dict: all, arm, throw(t) which swings, releases and flies the stone."""
    T = Acc(); r = random.Random(2); x, y, z = loc; ra = arm*.2; rb = arm*.8
    def beam(p, q, w=.18, A=T): p, q = Vector(p), Vector(q); v = q - p; A.box((0, 0, v.length/2), (w, w, v.length), .01, r.random(), Matrix.Translation(p) @ Vector((0, 0, 1)).rotation_difference(v).to_matrix().to_4x4())
    for e in (-1, 1): Y = e*.75; beam((-h*.75, Y, .1), (h*.75, Y, .1), .22); beam((-h*.5, Y, .15), (0, Y, h)); beam((h*.5, Y, .15), (0, Y, h)); beam((0, Y, .15), (0, Y, h)); beam((-h*.27, Y, h*.5), (h*.27, Y, h*.5), .13)
    for X in (-h*.7, 0, h*.7): beam((X, -.95, .1), (X, .95, .1), .2)
    fr_ = T.obj(stone('timber', .1), 'frame', loc=loc); ax = k.cyl(.07, 1.9, (x, y, z + h), iron(), 'Y'); A = Acc(); A.prism([(-ra - .15, -.13), (rb, -.055), (rb, .055), (-ra - .15, .13)], .2, .7); o = [A.obj(stone('timber', .1), 'arm', loc=(x, y, z + h))]; o += [k.boxes([((q, 0, 0), (.07, .25, .3 - .12*max(0, q)/rb)) for q in (-ra + .2, -.3, .3, rb*.35, rb*.65)], k.cloth('#9b7a48'), 0, 'lashing', (x, y, z + h))]; a = k.group('arm', o, (x, y, z + h)); st = math.atan2(h - .35, rb); st = min(st, .75)
    box_ = k.group('weight', [k.box((.85, .95, .8), (x - ra, y, z + h - .85), timber('#5d3d24'), .02), k.boxes([((x - ra + q, y, z + h - .85), (.06, .99, .84)) for q in (-.3, .3)], iron(), 0, 'bands'), k.boxes([((x - ra, y + e*.3, z + h - .22), (.08, .06, .55)) for e in (-1, 1)], iron(), 0, 'hanger'), k.rocks([(x - ra + r.uniform(-.33, .33), y + r.uniform(-.38, .38), z + h - .42 + r.uniform(0, .1)) for _ in range(40)], .1)], (x - ra, y, z + h))
    e0 = k.empty('hang', (x - ra, y, z + h)); k.parent(e0, a); tip = k.empty('tip', (x + rb, y, z + h)); k.parent(tip, a); B = k.rocks([(0, 0, 0)], .2, '#8d8579', '#a69c8e', 0, name='stone'); g = {'arm': a, 'weight': box_, 'stone': B}; S = {'t': 1e9}; piv = Vector((x, y, z + h)); SL = arm*.34
    # the long arm rests low towards -X; angle measured from +X about the axle, clockwise swing over the top
    a0, a1, rel = math.pi + st, math.pi*.42, math.pi*.6
    def ang(t): u = max(0, (t - S['t'])/.75); return a0 + (a1 - a0)*(u*u if u < 1 else 1 + .07*math.exp(-2.5*(u - 1))*math.sin(9*(u - 1)))
    urel = math.sqrt((rel - a0)/(a1 - a0))
    def tipat(q): return piv + rb*Vector((math.cos(q), 0, math.sin(q)))
    def sling(t):
        u = max(0, (t - S['t'])/.75); q = ang(t); w = min(1, u/urel); s = w*w*(3 - 2*w); lay = Vector((1, 0, -.02)); th = -.05 - s*(2*math.pi - (rel + .75) - .05); return tipat(q) + SL*Vector((math.cos(th), 0, math.sin(th)))
    ln = [rope(tip, B, .0, .012) for _ in (0,)]
    def f(t):
        q = ang(t); a.rotation_euler = (0, -q, 0); bpy.context.view_layer.update(); box_.location = e0.matrix_world.translation; box_.rotation_euler = (0, .12*math.sin(4*(t - S['t'])) if t > S['t'] else 0, 0); tr = S['t'] + .75*urel
        if t < tr: B.location = sling(t)
        else: v = (sling(tr) - sling(tr - .02))/.02; v = Vector((max(6, min(16, abs(v.x))), 0, max(7, min(13, abs(v.z))))); d = t - tr; B.location = sling(tr) + v*d - Vector((0, 0, 4.905*d*d))
        ln[0].hide_render = t >= tr
    k._callbacks.insert(len(k._callbacks) - 1, f); f(0)
    def throw(t): S['t'] = t; return t + .75*urel                               # returns the moment of release
    g['throw'] = throw; g['all'] = k.group('trebuchet', [fr_, ax]); return g

def sword(L=.85, curved=.0, guard='#e2a93a'):
    """Handle at the origin, blade up. curved .1-.2 gives a talwar-like blade."""
    n = 14; w = .024; c = lambda u: curved*L*u*u; P = [(c(i/n) - w*(1 - .3*i/n), .06 + (L - .1)*i/n) for i in range(n)] + [(c(1), .06 + L - .06)] + [(c(i/n) + w*(1 - .3*i/n), .06 + (L - .1)*i/n) for i in range(n - 1, -1, -1)]
    return k.group('sword', [k.extrude(P, .007, m=k.metal('#d5dbe2', .15, False), bevel=.002), k.cyl(.013, .13, m=k.cloth('#3a1f14')), k.box((.14, .035, .018), (0, 0, .062), k.metal(guard, .25, False), .006), k.ball(.024, (0, 0, -.075), k.metal(guard, .25, False))])
def spear(L=2.1): return k.group('spear', [k.cyl(.014, L, (0, 0, L*.2), timber()), k.extrude([(-.012, 0), (-.038, .07), (0, .27), (.038, .07), (.012, 0)], .012, (0, 0, L*.7), k.metal('#c9ced6', .2, False)), k.cyl(.02, .06, (0, 0, L*.69), gold())])
def bow(h=1.35):
    """Recurved bow and string; hold it in the left hand."""
    P = [(0, -.02 + .16*(1 - math.cos(u*2.2)) - .1*max(0, abs(u) - .78)/.22, u*h/2) for u in (i/12 for i in range(-12, 13))]; e0, e1 = P[0], P[-1]; return k.group('bow', [k.sweep(P, .013, timber('#7a4a24')), k.sweep([e0, e1], .003, k.cloth('#efe6cf'), smooth=False), k.cyl(.018, .12, (0, -.02, 0), k.cloth('#7a1f18'))])
def shield(r=.3, color='#7a2418', boss=4):
    """Round shield (dhal) facing -Y, grip at the origin."""
    m = gold(); S = [(0, .1), (r*.4, .088), (r*.75, .055), (r, 0), (r, -.012), (r*.75, .04), (r*.4, .072), (0, .084)]; o = [k.lathe([(a, -b) for a, b in S], (0, -.05, 0), k.mat(color, .35, 0, .25, 8, .1, .3), 'Y'), k.ring(r, .012, (0, -.045, 0), m, 'Y')] + [k.ball(.035, (p.x, -.05 - .078, p.z), m, (1, .5, 1)) for p in k.circle_pts(r*.42, boss, 'Y', start=.785)]; return k.group('shield', o)

def give(p, side, prop, tilt=0.):
    """Put a sword, spear, bow, tool or rope end in a person's hand. It stands upright when the forearm points forward (hands='grip')."""
    e = 1 if side == 'L' else -1; bpy.context.view_layer.update(); prop.parent = p.j['wr' + side]; prop.matrix_parent_inverse = Matrix.Identity(4); prop.location = (-e*.026, -.004, -.075); prop.rotation_euler = (math.radians(90 + tilt), 0, 0); return prop
def carry_shield(p, side, sh):
    """Strap a shield to the forearm, facing outwards."""
    e = 1 if side == 'L' else -1; bpy.context.view_layer.update(); sh.parent = p.j['el' + side]; sh.matrix_parent_inverse = Matrix.Identity(4); sh.location = (e*.045, 0, -.16); sh.rotation_euler = (0, 0, math.radians(90*e)); return sh

# ------------------------------------------------------------ people of the past
def _part(p, n): return next(o for o in p.meshes if o.name.split('.')[0] == n)
def bare(p):
    """Bare chest: the shirt surface becomes skin. Create the person with sleeves=.06 and hide the edge with armlets."""
    sk = _part(p, 'armL').data.materials[0]; _part(p, 'shirt').data.materials[0] = sk
    for n in ('collar', 'placket'):
        for o in [o for o in p.meshes if o.name.split('.')[0] == n]: p.meshes.remove(o); bpy.data.objects.remove(o)
    return p
def _H(p): return Vector((0, .008 + .0, p._P['neck'][2]))
def armlets(p, z=1.285, m=None): [p._add(k.bake(k.lathe([(.049, -.014), (.056, -.01), (.056, .01), (.049, .014)], (e*.186, 0, z), m or gold(), closed=True)), ['sh' + n]) for n, e in (('L', 1), ('R', -1))]; return p
def bangles(p, m=None): [p._add(k.bake(k.ring(.033, .006, (e*.185, 0, z), m or gold())), ['el' + n]) for n, e in (('L', 1), ('R', -1)) for z in (.85, .866)]; return p
def necklace(p, drop=.13, width=.02, m=None, y0=1.385):
    """Broad collar or chain lying on the chest, following the body."""
    f = lambda x, y, z: (width - abs(z - (y0 - drop*(1 - (abs(x)/.105)**2.2))))*90 if y < .0 and abs(x) < .1 else -1; p._add(k._patch(_part(p, 'shirt'), f, .012, m or gold(), 'necklace', .5), ['spine']); return p
def sash(p, color='#c2371f', width=.05, side=1):
    """Cloth across the chest and back, over the shoulder on +X (side=1) or -X."""
    p._add(k._patch(_part(p, 'shirt'), lambda x, y, z: min((width - abs((z - 1.17) - side*x*1.25)*.62)*60, (z - .95)*60, (.14 - side*x)*60), .013, k._cloth(color), 'sash', .2), ['spine']); return p
def cuirass(p, m=None, scale=True):
    """Breastplate; scale=True gives overlapping scales."""
    m = m or bronze(); key = ('scale', m.name)
    if scale and key not in k._mats:
        c = m.copy(); nt = c.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); t = nt.nodes.new('ShaderNodeTexBrick'); I = t.inputs; I['Scale'].default_value = 1; I['Brick Width'].default_value = .045; I['Row Height'].default_value = .03; I['Mortar Size'].default_value = .0035; I['Mortar Smooth'].default_value = 1.; nt.links.new(k._coord(nt, 1, 'XZ'), I['Vector']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1; nt.links.new(t.outputs['Fac'], inv.inputs[1]); k._bump(nt, b, inv.outputs[0], 1., .012); k._mats[key] = c
    if scale: m = k._mats[key]
    sh = _part(p, 'shirt'); p._add(k._patch(sh, lambda x, y, z: min((z - .97)*70, (1.375 - z - .9*max(0, .1 - abs(x))*(1 if y < 0 else .4))*70, (.158 - abs(x) + .25*max(0, 1.2 - z))*70), .017, m, 'cuirass'), ['hips', 'spine']); p._add(k._patch(sh, lambda x, y, z: min((z - .955)*90, (1.005 - z)*90), .026, k.mat('#4a2414', .5, 0, .3, 9, .1), 'warbelt'), ['hips'])
    for n, e in (('L', 1), ('R', -1)): p._add(k._sculpt([k._ell((e*.188, 0, 1.352 - .035*i), (.066 + .004*i, .066 + .003*i, .03)) for i in range(3)], .007, 2, 'pauldron', m), ['sh' + n])
    return p
def helmet(p, m=None, spike=True, guard=True):
    m = m or iron(); N = _H(p); h = _part(p, 'head'); z0 = N.z; c = lambda x, y, z: (z - z0 - (.222 if y < -.03 else .222 - 1.*min(.13, y + .03) if guard else .215))*60; p._add(k._patch(h, c, .026, m, 'helmet'), ['neck']); p._add(k.bake(k.loft([(.0, .101, .123), (.02, .102, .124)], (0, N.y + .012, z0 + .236), gold(), 40, 0)), ['neck'])
    if spike: p._add(k.bake(k.lathe([(.03, 0), (.022, .02), (.009, .035), (.012, .05), (.002, .13)], (0, N.y + .02, z0 + .372), gold(), seg=20)), ['neck'])
    return p
def turban(p, color='#c2371f', jewel=False, size=1.):
    """Wound cloth: crossing bands around the head."""
    N = _H(p); m = k._cloth(color); m2 = k._cloth(color, k=.82); C = N + Vector((0, .014, .262)); q = size
    for i in range(7):
        a = -.32 + .107*i; P = [C + Euler((a*(1 if i % 2 else -1), a*.5, 0)).to_matrix() @ Vector(((.092*q + .004*(i % 3))*math.cos(t), (.112*q + .004*(i % 3))*math.sin(t), .006*(i - 2))) for t in (2*math.pi*j/22 for j in range(22))]; p._add(k.bake(k.sweep(P, .027*q, m if i % 2 else m2, 10, True)), ['neck'])
    p._add(k.bake(k.ball(1., C + Vector((0, 0, .03)), m, (.104*max(q, .97), .128*max(q, .97), .096*max(q, .97)))), ['neck'])
    if jewel: p._add(k.bake(k.ball(.02, C + Vector((0, -.14*q, .03)), k.mat('#b0122a', .1, 0, 0, 1, 0, 1), (1, .5, 1.3))), ['neck']); p._add(k.bake(k.ring(.024, .005, C + Vector((0, -.138*q, .03)), gold(), 'Y')), ['neck'])
    return p
def crown(p, h=.24, m=None):
    """Tall tiered crown (makuta)."""
    N = _H(p); m = m or gold(); C = N + Vector((0, .014, .236)); s = h/.24; pr = [(.094, 0), (.104, .01), (.104, .035), (.093, .045), (.098, .07), (.086, .08), (.084, .11), (.07, .12), (.068, .145), (.052, .155), (.047, .18), (.03, .192), (.026, .21), (.016, .225), (.002, .24)]; o = k.lathe([(r, z*s) for r, z in pr], C, m); o.scale = (1, 1.17, 1); p._add(k.bake(o), ['neck'])
    for i in range(12): a = 2*math.pi*i/12; p._add(k.bake(k.ball(.0085, C + Vector((.105*math.cos(a), .123*math.sin(a), .022)), k.mat(('#b0122a', '#0f7a4a')[i % 2], .1, 0, 0, 1, 0, 1))), ['neck'])
    p._add(k.bake(k.extrude([(-.03, 0), (.03, 0), (.038, .05), (0, .115), (-.038, .05)], .012, C + Vector((0, -.122, .012)), m)), ['neck']); return p

ROLES = ('king', 'queen', 'soldier', 'archer', 'guard', 'mason', 'sailor', 'merchant', 'villager')
def person(role='mason', loc=(0, 0, 0), face=0, color=None, lower=None, arms=True, **kw):
    """Dressed figure of the past, a k.Person with period clothes: king queen soldier archer guard mason sailor merchant villager.
    Generic south-Indian-inspired dress: adjust colours, crown and armour to the period. kw goes to k.Person. p.props holds what the hands carry."""
    D = {'king': ('#7a1230', '#f0e2b8'), 'queen': ('#7a1230', '#c98a1c'), 'soldier': ('#5a2a1c', '#a8361f'), 'archer': ('#6b4a2a', '#d8c49a'), 'guard': ('#24365e', '#e6dcc4'), 'mason': ('#a87850', '#cdbb94'), 'sailor': ('#a87850', '#3d5d78'), 'merchant': ('#e6d9b8', '#efe6d0'), 'villager': ('#b9793f', '#e2d6b8')}[role]
    b = role in ('king', 'mason', 'sailor', 'archer'); a = dict(shirt=color or D[0], lower=lower or D[1], style='lungi', sleeves=.06 if b else .15, hands='grip' if role in ('soldier', 'archer', 'guard', 'mason') else 'relaxed'); a.update({'queen': dict(style='saree', hair_style='bun', moustache=False), 'sailor': dict(style='shorts'), 'guard': dict(style='pants')}.get(role, {})); a.update(kw); p = k.Person(loc, face, **a); p.props = []
    if b: bare(p); armlets(p, m=gold() if role == 'king' else k.cloth('#7a3a1c'))
    if role == 'king': crown(p); necklace(p, .12); necklace(p, .21, .012); bangles(p); sash(p, color or '#a01832', .045)
    elif role == 'queen': necklace(p, .1); necklace(p, .2, .012); bangles(p); crown(p, .13)
    elif role == 'soldier':
        cuirass(p); helmet(p, bronze())
        if arms: s = spear(); give(p, 'R', s); sh = shield(); carry_shield(p, 'L', sh); p.props += [s, sh]; p.pose(0, shR=(-8, 6, 0), elR=(-82, 0, 0), shL=(-6, -10, 0), elL=(-60, 0, 0))
    elif role == 'archer':
        turban(p, '#8a3a1c', size=.92)
        if arms: w = bow(); give(p, 'L', w); p.props.append(w); p.pose(0, shL=(-10, -8, 0), elL=(-80, 0, 0))
    elif role == 'guard':
        turban(p, '#d8a02c'); sash(p, '#d8a02c', .03)
        if arms: s = sword(.8, .14); give(p, 'R', s); p.props.append(s); p.pose(0, shR=(-6, 6, 0), elR=(-80, 0, 0))
    elif role == 'mason': turban(p, '#d9cdb0', size=.88)
    elif role == 'sailor': turban(p, '#b5432a', size=.86)
    elif role == 'merchant': turban(p, '#d98a2c', True); sash(p, '#8a2f4a', .035)
    elif role == 'villager': turban(p, '#e4dcc6', size=.9)
    return p

def _gait(p, u, carry=False, amp=1.):
    """Walking pose at phase u (0..1), used for crowds."""
    s = math.sin(2*math.pi*u); c = math.cos(2*math.pi*u); g = (.62 if any(o.name.startswith('skirt') for o in p.meshes) else 1)*amp; P = dict(hipL=(-24*s*g, 0, 0), hipR=(24*s*g, 0, 0), knL=(6 + 40*g*max(0, c), 0, 0), knR=(6 + 40*g*max(0, -c), 0, 0), spine=(3, 0, 0))
    if not carry: P.update(shL=(18*s + 3, -7, 0), shR=(-18*s + 3, 7, 0), elL=(-22, 0, 0), elR=(-22, 0, 0))
    for n, a in P.items(): p.j[n].rotation_quaternion = Euler([math.radians(x) for x in a]).to_quaternion()
def _cheer(p, u, side='R'):
    s = math.sin(2*math.pi*u)
    for n, a in {'sh' + side: (-158 + 12*s, 8 if side == 'R' else -8, 0), 'el' + side: (-28 - 16*s, 0, 0), 'spine': (-3 + 2*s, 0, 0)}.items(): p.j[n].rotation_quaternion = Euler([math.radians(x) for x in a]).to_quaternion()
def _idle(p, u):
    s = math.sin(2*math.pi*u); p.j['spine'].rotation_quaternion = Euler((math.radians(1.5*s), 0, math.radians(2*s))).to_quaternion(); p.j['neck'].rotation_quaternion = Euler((0, 0, math.radians(9*s))).to_quaternion()

def _frozen(p, fn, phases, detail):
    """Person -> one light mesh plus its vertex positions at every phase."""
    objs = list(p.meshes); extra = [o for q in p.props for o in k.tree_of(q) if o.type in ('MESH', 'CURVE')]
    for o in objs:
        m = o.modifiers['rig']; m.show_viewport = False; n = len(o.data.polygons); r = 1 if n < 250 else detail*(2 if n < 3000 or o.name.startswith('head') else 1); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = min(1, r); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()), preserve_all_data_layers=True, depsgraph=bpy.context.evaluated_depsgraph_get()); o.modifiers.remove(d); o.data = me; m.show_viewport = True
    for o in extra:
        if o.type == 'MESH' and len(o.data.polygons) > 250: o.data = o.data.copy(); d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .3
    inv = p.root.matrix_world.inverted(); S = []; F, mats, MI, SM = [], [], [], []
    for a in [q for q in [p.j[n] for n in p.j]]: a.animation_data_clear()
    for i in range(phases):
        fn(p, i/phases); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); V = []
        for o in objs + extra:
            e = o.evaluated_get(dg); me = e.to_mesh(); M = np.array(inv @ e.matrix_world); a = np.empty(len(me.vertices)*3, 'f'); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3); n = sum(map(len, V)); V.append(a @ M[:3, :3].T + M[:3, 3])
            if i == 0:
                for s in o.material_slots: mats += [s.material] if s.material not in mats else []
                sl = [mats.index(s.material) for s in o.material_slots] or [0]; F += [tuple(q + n for q in f.vertices) for f in me.polygons]; MI += [sl[min(f.material_index, len(sl) - 1)] for f in me.polygons]; SM += [f.use_smooth for f in me.polygons]
            e.to_mesh_clear()
        S.append(np.concatenate(V))
    if len(F) > 40000: print('WARN crowd figure is heavy:', len(F), 'faces; lower detail=')
    me = bpy.data.meshes.new('figure'); me.from_pydata(S[0].tolist(), [], F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', MI); me.polygons.foreach_set('use_smooth', SM); me.update()
    for o in {*extra, *[x for q in p.props for x in k.tree_of(q)], *objs, *k.tree_of(p.root)}: bpy.data.objects.remove(o)
    return me, S

def crowd(spots, looks, action='march', face=0, t0=0., t1=None, detail=.07, period=1.1, speed=None, jitter=.12, seed=1, beat=True):
    """Many people for little cost. spots=[(x, y[, z]), ...]; looks=[dict(role='soldier', color=..), ...] (2-4 looks are enough); action march | cheer | idle.
    beat=True marches in step (an army); False gives a loose crowd. Marchers move forward on their own. Returns the group."""
    r = random.Random(seed); t1 = t1 if t1 is not None else k._cam.get('dur', 4) + .5; g = k.empty('crowd'); fn = {'march': lambda p, u: _gait(p, u, bool(p.props)), 'cheer': _cheer, 'idle': _idle}[action]; per = period if action != 'idle' else period*3; cp = []; ph = [0.] if beat and action == 'march' else [0., .375, .75]
    for L in looks:
        L = dict(L); p = person(**L); sc = L.get('scale', 1.); me, S = _frozen(p, fn, 8, detail)
        for f in ph:
            q = me.copy(); o = bpy.data.objects.new('figure', q); k._link(o); _cycle(o, S, t0, t1, per*(1 if len(ph) == 1 else r.uniform(.92, 1.08)), f); cp.append((q, sc)); bpy.data.objects.remove(o)
    for i, s in enumerate(spots):
        q, sc = r.choice(cp); o = k._link(bpy.data.objects.new('figure', q)); o.parent = g; j = jitter*(.35 if beat else 1); o.location = (s[0] + r.uniform(-j, j), s[1] + r.uniform(-j, j), s[2] if len(s) > 2 else 0); o.rotation_euler = (0, 0, math.radians(face + r.uniform(-25, 25)*(0 if action == 'march' else 1))); o.scale = (sc*r.uniform(.96, 1.04),)*3
    if action == 'march': v = speed if speed is not None else .95/period; a = math.radians(face); k.move(g, t0, t1, Vector((math.sin(a), -math.cos(a), 0))*v*(t1 - t0), 'linear')
    return g
def ranks(nx, ny, dx=.9, dy=1.2, centre=(0, 0)): return [(centre[0] + (i - (nx-1)/2)*dx, centre[1] + (j - (ny-1)/2)*dy) for j in range(ny) for i in range(nx)]

# ------------------------------------------------------------ animals
def _beast(parts, rig, m, voxel, period, t0, t1, still, phases=8):
    """parts: (object, kind); rig: legs [(x, y, hip z, knee z, phase, front?)] ; vertex positions are computed for each step phase."""
    out = []
    for o, own in parts:
        V = np.array([v.co for v in o.data.vertices]); S = []
        for i in range(phases):
            u = i/phases; P = V.copy()
            if not still:
                for lx, ly, hz, kz, ph, amp, front in rig['legs']:
                    w = 2*math.pi*(u + ph); sw = math.radians(amp)*math.sin(w); bend = math.radians(amp*1.9)*max(0, -math.cos(w)); side = np.clip((V[:, 0]*np.sign(lx))/.06 + .5, 0, 1) if lx else 1.; near = np.clip(1.25 - np.abs(V[:, 1] - ly)/rig['reach'], 0, 1); ho = np.clip((hz - V[:, 2])/rig['blend'] + .5, 0, 1); W = side*np.clip(near*4, 0, 1)*ho*(1 if own == 'body' else 0)
                    if own != 'body': continue
                    kn = np.clip((kz - V[:, 2])/(rig['blend']*.5) + .5, 0, 1)*np.clip(near*4, 0, 1)*side; e = 1 if front else rig.get('hind', -1); a = bend*kn*e; y, z = P[:, 1] - ly, P[:, 2] - kz; y2, z2 = y*np.cos(a) - z*np.sin(a), y*np.sin(a) + z*np.cos(a); y1, z1 = np.where(kn > 0, y2, y) + ly, np.where(kn > 0, z2, z) + kz
                    a = sw*W; y, z = y1 - ly, z1 - hz; P[:, 1] = y*np.cos(a) - z*np.sin(a) + ly; P[:, 2] = y*np.sin(a) + z*np.cos(a) + hz + rig.get('lift', .04)*max(0, -math.cos(w))*kn
            rig['extra'](P, V, u, own); 
            if not still: P[:, 2] += rig['bob']*math.sin(4*math.pi*u)
            S.append(P)
        _cycle(o, S, t0, t1, period); out.append(o)
    return out

def _step(loc, to, t0, t1, stride, still):
    """Seconds per step cycle so that the feet do not slide at the asked speed."""
    if to is None: return still
    v = (Vector(to) - Vector(loc)).length/max(.01, t1 - t0); T = stride/max(v, .05)
    if T < still*.33: print(f'WARN animal walks at {v:.1f} m/s: too fast for a walk, feet will slide')
    return max(still*.33, min(still*2.2, T))

def elephant(loc=(0, 0, 0), face=0, to=None, t0=0., t1=None, scale=1., cloth='#a01832', harness=False, tusks=True, color='#6f6862', howdah=False):
    """Asian elephant, 2.7 m at the shoulder, facing -Y. to=(x,y,z) walks there. harness=True adds a chest band and rope point g['hitch'].
    Returns dict: all, hitch, neck and back (seats for ride())."""
    t1 = t1 if t1 is not None else k._cam.get('dur', 4) + .5; E = lambda c, r: k._ell(c, r); hide = k.mat(color, .85, 0, .45, 3., .9)
    B = [E((0, .15, 1.85), (.72, 1.25, .78)), E((0, .95, 1.75), (.64, .62, .74)), E((0, -.75, 1.95), (.6, .6, .7)), E((0, -1.25, 2.25), (.4, .5, .42)), E((0, -1.62, 2.42), (.4, .42, .47)), E((.16, -1.72, 2.72), (.22, .24, .2)), E((-.16, -1.72, 2.72), (.22, .24, .2)), E((0, -1.85, 2.05), (.26, .27, .24)), E((0, -1.7, 1.83), (.15, .26, .13))]
    for e in (-1, 1):
        B += [k.loft([(.0, .2, .22), (.06, .21, .23, (0, -.02)), (.25, .17, .18), (.7, .18, .19), (1.1, .22, .25), (1.6, .27, .34)], (e*.38, -.72, 0)), k.loft([(.0, .19, .21), (.06, .2, .22, (0, -.02)), (.25, .165, .18), (.65, .18, .2, (0, .04)), (1.05, .24, .3, (0, -.02)), (1.6, .3, .42)], (e*.36, 1.02, 0))]
    tr = [(0, -1.98, 2.18, .2), (0, -2.12, 1.95, .175), (0, -2.2, 1.6, .15), (0, -2.22, 1.25, .125), (0, -2.2, .92, .105), (0, -2.22, .64, .088), (0, -2.33, .46, .075), (0, -2.47, .44, .064)]; T = []
    for a, b in zip(tr, tr[1:]): T += [E(Vector(a[:3]).lerp(Vector(b[:3]), q), (a[3] + (b[3] - a[3])*q,)*3) for q in (0, .33, .66)]
    B += T; tl = [(0, 1.62, 2.05, .07), (0, 1.76, 1.7, .05), (0, 1.8, 1.2, .035), (0, 1.8, .85, .05)]
    for a, b in zip(tl, tl[1:]): B += [E(Vector(a[:3]).lerp(Vector(b[:3]), q/6), (a[3] + (b[3] - a[3])*q/6,)*3) for q in range(7)]
    body = k._sculpt(B, .04, 5, 'elephant', hide); parts = [(body, 'body')]
    for e in (-1, 1):
        n = 11; EV, EF = [], []; out = [(0, .16), (.2, .3), (.42, .27), (.56, .08), (.55, -.18), (.42, -.42), (.24, -.58), (.12, -.38), (.03, -.12)]; C = Vector((e*.33, -1.42, 2.42)); O = [Vector((e*a*.62, a*.78, b)) for a, b in out]; m_ = len(O); mid = sum(O, Vector())/m_
        for d in (-.018, .018):
            EV += [C + p + Vector((0, d, 0)) for p in O] + [C + mid.lerp(p, .55) + Vector((e*.05, d - .03, 0)) for p in O] + [C + mid + Vector((e*.06, d - .04, 0))]
        s = 2*m_ + 1
        for h in (0, s): EF += [(h + i, h + (i+1) % m_, h + m_ + (i+1) % m_, h + m_ + i) for i in range(m_)] + [(h + m_ + i, h + m_ + (i+1) % m_, h + 2*m_) for i in range(m_)]
        EF += [(i, (i+1) % m_, s + (i+1) % m_, s + i) for i in range(m_)]; o = k._obj('ear', EV, EF, hide, False); q = o.modifiers.new('s', 'SUBSURF'); q.levels = q.render_levels = 2; o = k.bake(o); o.data.shade_smooth(); parts.append((o, 'earL' if e > 0 else 'earR'))
        o = k.bake(k.ball(.042, (e*.335, -1.86, 2.42), k.mat('#1a120c', .1, 0, 0, 1, 0, 1))); o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4); parts.append((o, 'head'))
        if tusks: o = k.bake(k.sweep([(e*.17, -1.95, 1.95), (e*.21, -2.25, 1.72), (e*.23, -2.55, 1.66), (e*.21, -2.82, 1.76)], .048, k.mat('#efe6cf', .35, 0, .15, 5, 0))); V = np.array([v.co for v in o.data.vertices]); parts.append((o, 'head'))
    def patch(f, off, m, name): o = k._patch(body, f, off, m, name, .15); parts.append((o, 'body')); return o
    if cloth: patch(lambda x, y, z: min((.62 - abs(y - .15))*12, (z - 1.45)*12), .05, k._cloth(cloth), 'rug'); patch(lambda x, y, z: min((.62 - abs(y - .15))*12, (z - 1.45)*12, max((abs(y - .15) - .5)*20, (1.6 - z)*20)), .065, gold(), 'rug_border'); patch(lambda x, y, z: min((z - 2.38 - .9*abs(x))*9, (-1.5 - y)*9), .035, k._cloth(cloth), 'headcloth')
    if harness: patch(lambda x, y, z: min((.09 - abs(y + .98 + (z - 1.8)*.28))*22, 9 if z > 1.1 else -1), .06, k.cloth('#8a6a3c'), 'band')
    def extra(P, V, u, own):
        s = math.sin(2*math.pi*u)
        if own == 'body':
            w = np.clip((2.1 - V[:, 2])/1.6, 0, 1)*np.clip((-1.9 - V[:, 1])/.12, 0, 1); P[:, 0] += .22*s*w**1.5; P[:, 1] += .05*math.cos(2*math.pi*u)*w; w = np.clip((V[:, 1] - 1.66)/.1, 0, 1)*np.clip((2. - V[:, 2])/1.1, 0, 1); P[:, 0] += .16*math.cos(2*math.pi*u)*w
        elif own[:3] == 'ear': e = 1 if own[-1] == 'L' else -1; a = (.14 + .2*max(0, s))*np.clip((np.abs(V[:, 0]) - .33)/.3, 0, 1); P[:, 1] -= a*.55; P[:, 0] += e*a*.1
    rig = {'legs': [(.36, 1.02, 1.5, .62, 0, 13, False), (.38, -.72, 1.45, .68, .75, 13, True), (-.36, 1.02, 1.5, .62, .5, 13, False), (-.38, -.72, 1.45, .68, .25, 13, True)], 'hind': 1, 'lift': .13, 'reach': .62, 'blend': .5, 'extra': extra, 'bob': .015}
    for o, _ in parts: o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    O = _beast(parts, rig, hide, .04, _step(loc, to, t0, t1, 1.35*scale, 3.2) if to is not None else 3.2, t0, t1, to is None); g = {'hitch': k.empty('hitch', (0, 1.0, 1.7)), 'back': k.empty('back', (0, .2, 2.68)), 'neck': k.empty('neck', (0, -1.05, 2.72))}
    if howdah: A = Acc(); [A.box(c, d, .01, .6) for c, d in (((0, .25, 2.7), (1.3, 1.3, .1)), ((0, .88, 2.95), (1.3, .06, .4)), ((0, -.38, 2.88), (1.3, .06, .26)), ((.62, .25, 2.92), (.06, 1.3, .34)), ((-.62, .25, 2.92), (.06, 1.3, .34)))]; O.append(A.obj(gold(), 'howdah'))
    return _place(g, O + [g['hitch'], g['back'], g['neck']], loc, face, to, t0, t1, scale, 'elephant')

def ride(p, beast, seat='back', reins=True):
    """Seat a person (style pants or shorts) on a horse or elephant; seat='neck' for an elephant driver."""
    s = beast[seat]; p.root.parent = s; p.root.matrix_parent_inverse = Matrix.Identity(4); p.root.location = (0, .02, -.86); p.root.rotation_quaternion = (1, 0, 0, 0); wide = 34 if seat != 'back' or 'neck' not in beast else 48
    p.pose(0, hipL=(-38, -wide, 0), hipR=(-38, wide, 0), knL=(58, 0, 0), knR=(58, 0, 0), spine=(4, 0, 0))
    if reins: p.pose(0, shL=(-22, -4, 0), shR=(-22, 4, 0), elL=(-62, 0, 0), elR=(-62, 0, 0))
    return p

def _place(g, O, loc, face, to, t0, t1, scale, name):
    a = k.group(name, O); a.scale = (scale,)*3; a.location = loc
    if to is not None: d = Vector(to) - Vector(loc); face = math.degrees(math.atan2(d.x, -d.y)); k.key(a, 'location', [(t0, Vector(loc)), (t1, Vector(to))], 'linear')
    a.rotation_euler = (0, 0, math.radians(face)); g['all'] = a; return g

def _four(name, B, m, voxel, legs, reach, blend, loc, face, to, t0, t1, scale, period, extra, more, empties, bob_=.02):
    body = k._sculpt(B, voxel, 14, name, m); parts = [(body, 'body')] + more(body)
    for o, _ in parts: o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    O = _beast(parts, {'legs': legs, 'reach': reach, 'blend': blend, 'extra': extra, 'bob': bob_}, m, voxel, period, t0, t1, to is None); g = {n: k.empty(n, p) for n, p in empties.items()}; return _place(g, O + list(g.values()), loc, face, to, t0, t1, scale, name)

def _chain(pts, E):
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(2, int((Vector(b[:3]) - Vector(a[:3])).length/(min(a[3], b[3])*.45))); out += [E(Vector(a[:3]).lerp(Vector(b[:3]), q/n), [a[3] + (b[3] - a[3])*q/n]*3 if len(a) < 5 else [a[i] + (b[i] - a[i])*q/n for i in (3, 4, 5)]) for q in range(n + 1)]
    return out

def horse(loc=(0, 0, 0), face=0, to=None, t0=0., t1=None, scale=1., color='#5a3018', mane='#17100c', cloth='#a01832'):
    """Riding horse, 1.5 m at the withers. Walks when to= is given. Returns dict: all, back."""
    t1 = t1 if t1 is not None else k._cam.get('dur', 4) + .5; E = k._ell; m = k.mat(color, .5, 0, .2, 3, .05); mm = k._hairmat(mane)
    B = _chain([(0, .62, 1.17, .25, .3, .29), (0, .3, 1.13, .275, .3, .3), (0, -.1, 1.1, .275, .3, .31), (0, -.42, 1.14, .24, .3, .34)], E) + _chain([(0, -.55, 1.25, .17, .24, .25), (0, -.8, 1.55, .115, .17, .19), (0, -.97, 1.8, .085, .13, .14)], E) + _chain([(0, -1.0, 1.83, .1, .12, .115), (0, -1.16, 1.7, .085, .1, .1), (0, -1.36, 1.5, .06, .07, .07), (0, -1.43, 1.43, .062, .062, .062)], E) + [E((e*.055, -.95, 1.98), (.026, .022, .075)) for e in (-1, 1)]
    for e in (-1, 1): B += _chain([(e*.14, -.42, 1.0, .12, .15, .2), (e*.14, -.42, .72, .07, .08, .1), (e*.14, -.43, .46, .052, .055, .055), (e*.14, -.41, .2, .034, .038, .05), (e*.14, -.45, .09, .042, .045, .04)], E) + _chain([(e*.12, .62, 1.08, .13, .24, .25), (e*.14, .58, .76, .09, .13, .13), (e*.14, .72, .5, .05, .065, .07), (e*.14, .66, .2, .036, .04, .05), (e*.14, .62, .09, .042, .046, .04)], E)
    def more(b):
        P = [(k.bake(k.lathe([(.062, 0), (.058, .02), (.046, .075)], (e*.14, y - .012, 0), k.mat('#1a1410', .6), seg=20)), 'hoof%d%d' % (e, y > 0)) for e in (-1, 1) for y in (-.45, .62)]
        P.append((k._patch(b, lambda x, y, z: min((.034 - abs(x))*60, (z - 1.42)*12, (y + .7 + (z - 1.55)*.84)*25) if y < -.45 else -1, .05, mm, 'mane', .3), 'body')); P.append((k._sculpt(_chain([(0, .88, 1.3, .045), (0, 1.02, 1.1, .07), (0, 1.05, .75, .065), (0, 1.03, .5, .02)], E), .014, 2, 'tail', mm), 'tail'))
        P += [(k.bake(k.ball(.021, (e*.078, -1.1, 1.8), k.mat('#0c0806', .08, 0, 0, 1, 0, 1))), 'head') for e in (-1, 1)]
        if cloth: P.append((k._patch(b, lambda x, y, z: min((.3 - abs(y - .08))*25, (z - .98)*25), .025, k._cloth(cloth), 'saddle', .1), 'body'))
        P.append((k._patch(b, lambda x, y, z: (.016 - abs(z - 1.6 - (y + 1.2)*.55))*90 if y < -1.1 else -1, .008, k.mat('#3a1d10', .5), 'bridle'), 'body')); return P
    L = [(.14, .62, 1.0, .5, 0, 20, False), (.14, -.42, .98, .46, .75, 20, True), (-.14, .62, 1.0, .5, .5, 20, False), (-.14, -.42, .98, .46, .25, 20, True)]
    def extra(P, V, u, own):
        if own == 'tail': w = np.clip((1.25 - V[:, 2])/.7, 0, 1); P[:, 0] += .09*math.sin(2*math.pi*u)*w
        if own == 'body' or own == 'head': w = np.clip((-.6 - V[:, 1])/.5, 0, 1); P[:, 2] += .025*math.sin(4*math.pi*u)*w
        if own[:4] == 'hoof' and to is not None: _hoof(P, V, u, L, own)
    return _four('horse', B, m, .018, L, .3, .22, loc, face, to, t0, t1, scale, _step(loc, to, t0, t1, 1.37*scale, 2.4), extra, more, {'back': (0, .08, 1.45)})

def _hoof(P, V, u, L, own):
    """Hooves are separate parts that follow their own leg rigidly."""
    lx = 1 if '-' not in own else -1; back = own.endswith('1')
    for x, ly, hz, kz, ph, amp, front in L:
        if (x > 0) != (lx > 0) or front == back: continue
        w = 2*math.pi*(u + ph); a = math.radians(amp*1.9)*max(0, -math.cos(w))*(1 if front else -1); y, z = V[:, 1] - ly, V[:, 2] - kz; Y, Z = y*math.cos(a) - z*math.sin(a) + ly, y*math.sin(a) + z*math.cos(a) + kz; a = math.radians(amp)*math.sin(w); y, z = Y - ly, Z - hz; P[:, 1] = y*math.cos(a) - z*math.sin(a) + ly; P[:, 2] = y*math.sin(a) + z*math.cos(a) + hz + .04*max(0, -math.cos(w))

def bullock(loc=(0, 0, 0), face=0, to=None, t0=0., t1=None, scale=1., color='#d9d0c0', horns='#c2371f'):
    """Zebu bullock with hump and painted horns, for carts and hauling. Returns dict: all, yoke."""
    t1 = t1 if t1 is not None else k._cam.get('dur', 4) + .5; E = k._ell; m = k.mat(color, .7, 0, .25, 3, .1)
    B = _chain([(0, .66, 1.04, .24, .28, .28), (0, .3, .98, .285, .3, .32), (0, -.1, .97, .29, .3, .34), (0, -.45, 1.0, .25, .3, .35)], E) + _chain([(0, -.22, 1.22, .08, .14, .12), (0, -.42, 1.35, .085, .17, .16), (0, -.6, 1.24, .09, .15, .14)], E) + _chain([(0, -.62, 1.12, .15, .22, .24), (0, -.92, 1.25, .11, .16, .17)], E) + _chain([(0, -1.0, 1.3, .105, .11, .12), (0, -1.17, 1.13, .08, .09, .09), (0, -1.32, .98, .068, .07, .065)], E) + _chain([(0, -.62, .82, .03, .1, .09), (0, -.86, .98, .022, .08, .1)], E) + [E((e*.17, -.98, 1.27), (.1, .03, .05)) for e in (-1, 1)]
    for e in (-1, 1): B += _chain([(e*.15, -.45, .85, .11, .13, .18), (e*.15, -.44, .55, .07, .08, .09), (e*.15, -.44, .36, .056, .06, .06), (e*.15, -.42, .14, .04, .043, .05), (e*.15, -.45, .06, .055, .06, .05)], E) + _chain([(e*.13, .66, .93, .12, .22, .23), (e*.15, .63, .62, .08, .11, .12), (e*.15, .74, .4, .052, .065, .06), (e*.15, .7, .14, .04, .043, .05), (e*.15, .67, .06, .055, .06, .05)], E)
    def more(b):
        P = [(k.bake(k.sweep([(e*.06, -.98, 1.4), (e*.16, -.98, 1.5), (e*.2, -.95, 1.66), (e*.15, -.9, 1.82)], .024, k.mat(horns, .35, 0, .1, 5, 0, .4))), 'head') for e in (-1, 1)] + [(k.bake(k.ball(.021, (e*.093, -1.1, 1.24), k.mat('#0c0806', .08, 0, 0, 1, 0, 1))), 'head') for e in (-1, 1)]
        P.append((k._sculpt(_chain([(0, .92, 1.2, .035), (0, 1.0, .9, .022), (0, 1.0, .55, .02), (0, 1.0, .42, .045), (0, 1.0, .3, .02)], E), .012, 2, 'tail', m), 'tail')); return P
    L = [(.15, .66, .86, .4, 0, 17, False), (.15, -.45, .84, .36, .75, 17, True), (-.15, .66, .86, .4, .5, 17, False), (-.15, -.45, .84, .36, .25, 17, True)]
    def extra(P, V, u, own):
        if own == 'tail': w = np.clip((1.15 - V[:, 2])/.7, 0, 1); P[:, 0] += .08*math.sin(2*math.pi*u)*w
        elif own in ('body', 'head'): w = np.clip((-.7 - V[:, 1])/.4, 0, 1); P[:, 2] += .025*math.sin(2*math.pi*u)*w
    return _four('bullock', B, m, .018, L, .32, .22, loc, face, to, t0, t1, scale, _step(loc, to, t0, t1, 1.*scale, 2.6), extra, more, {'yoke': (0, -.62, 1.42)})
