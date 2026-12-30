"""space - topic pack for mechanism explainers about space. In scene.py:  import space as sp
Uses scene units, not real scale: pick sizes that read on screen and SAY SO in the video when scale is false.
Suggested sizes: planets r = 1..3, rockets about 4 tall. All times are seconds relative to the shot."""
import math, os, random
import bpy
from mathutils import Vector, Matrix, Euler
import mk as k

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'space')
_m = {}

# ------------------------------------------------------------ environment
def deep_space(sun_from=-60, sun_up=12, energy=4.5, stars=1400, milky=.5, fill=.05, seed=3):
    """Black sky, stars, one hard sun (space has no scattered light: keep fill low, but not 0).
    sun_from: 0 = behind the camera, +-90 = from the side (best for planets), 180 = behind the subject."""
    k.sky('studio', sun_from=sun_from, clouds=0, energy=energy, elevation=sun_up)
    w = bpy.context.scene.world; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    for l in list(bg.inputs[0].links): nt.links.remove(l)
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.2; n.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Generated'], n.inputs['Vector'])
    band = nt.nodes.new('ShaderNodeVectorMath'); band.operation = 'DOT_PRODUCT'; band.inputs[1].default_value = Vector((.55, .1, .83)).normalized(); nt.links.new(tc.outputs['Generated'], band.inputs[0])
    ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(band.outputs['Value'], ab.inputs[0])
    a = k._ramp(nt, ab.outputs[0], [(0, (1,)*4), (.32, (0, 0, 0, 1))]); b = k._ramp(nt, n.outputs[0], [(.38, (0, 0, 0, 1)), (.75, k.hexc('#7f8fc8'))])
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; nt.links.new(a, mx.inputs[1]); nt.links.new(b, mx.inputs[2])
    ad = nt.nodes.new('ShaderNodeMixRGB'); ad.blend_type = 'ADD'; ad.inputs[0].default_value = 1; ad.inputs[1].default_value = (.004*fill/.05, .006*fill/.05, .013*fill/.05, 1)
    sc = nt.nodes.new('ShaderNodeMixRGB'); sc.blend_type = 'MULTIPLY'; sc.inputs[0].default_value = 1; sc.inputs[2].default_value = (milky*.12,)*3 + (1,); nt.links.new(mx.outputs[0], sc.inputs[1]); nt.links.new(sc.outputs[0], ad.inputs[2])
    nt.links.new(ad.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.
    if stars:
        r = random.Random(seed); P = [([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])]; T = []
        for _ in range(stars):
            v = Vector([r.gauss(0, 1) for _ in range(3)]).normalized() * 380; T.append((0, Matrix.Translation(v) @ Matrix.Scale(.16 + .5 * r.random()**5, 4), r.random()))
        m, nt, b = k._newmat('stars'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'var'
        nt.links.new(k._ramp(nt, at.outputs['Fac'], [(0, k.hexc('#ffd9b0')), (.4, k.hexc('#ffffff')), (1, k.hexc('#a9c4ff'))]), b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.2; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
        o = k.merged(P, T, m, 'stars'); o.visible_shadow = False

# ---------------------------------------------------------------- planets
def _latlong(nt):
    """Object position -> longitude/latitude image coordinates, no UVs needed."""
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeVectorMath'); nz.operation = 'NORMALIZE'; nt.links.new(tc.outputs['Object'], nz.inputs[0])
    s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(nz.outputs[0], s.inputs[0])
    def M(op, a, b=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    u = M('ADD', M('DIVIDE', M('ARCTAN2', s.outputs['Y'], s.outputs['X']), 2*math.pi), .5); v = M('ADD', M('DIVIDE', M('ARCSINE', s.outputs['Z']), math.pi), .5)
    c = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(u, c.inputs[0]); nt.links.new(v, c.inputs[1]); return c.outputs[0], nz.outputs[0], s.outputs['Z']

def _img(nt, vec, name):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.abspath(os.path.join(TEX, name)), check_existing=True); nt.links.new(vec, t.inputs[0]); return t.outputs[0]

BANDS = {  # colour stops from south pole to north pole (stylised, not maps)
    'jupiter': ['#8f7a68', '#c9a987', '#e8dcc4', '#b06f45', '#efe3cd', '#c48a5e', '#f2ead9', '#a9643c', '#dcc4a0', '#9a8472'],
    'saturn': ['#a8946a', '#d9c48e', '#efdfb0', '#d8bd84', '#f0e2b8', '#cbb07a', '#b39c6c'],
    'uranus': ['#9ed6dc', '#b5e4e8', '#a6dce2'], 'neptune': ['#2c4fb0', '#3f6ede', '#345cc8', '#4a7cf0', '#2c4fb0'], 'venus': ['#c99a52', '#ecd29a', '#d9b06a', '#f0dcae', '#c99a52']}
ROCKY = {'mars': ('#6b2f1a', '#c1592c', '#dc9560'), 'mercury': ('#57524d', '#8d8680', '#bdb5ab'), 'rock': ('#4b4a4c', '#7d7a78', '#a8a29b')}

def planet_mat(kind):
    if kind in _m and _m[kind].name in bpy.data.materials: return _m[kind]
    m, nt, b = k._newmat(kind); uv, n, z = _latlong(nt); b.inputs['Roughness'].default_value = .85
    if kind in ('earth', 'moon'):
        c = _img(nt, uv, kind + '.jpg'); nt.links.new(c, b.inputs['Base Color'])
        if kind == 'moon': k._bump(nt, b, c, .6, .03)
        else:
            b.inputs['Roughness'].default_value = .55; g = _img(nt, uv, 'earth_night.jpg')      # city lights only on the dark side
            sun = next(o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'); bpy.context.view_layer.update(); d = sun.matrix_world.to_quaternion() @ Vector((0, 0, 1))
            ge = nt.nodes.new('ShaderNodeNewGeometry'); dt = nt.nodes.new('ShaderNodeVectorMath'); dt.operation = 'DOT_PRODUCT'; dt.inputs[1].default_value = d; nt.links.new(ge.outputs['Normal'], dt.inputs[0])
            mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1; nt.links.new(k._ramp(nt, dt.outputs['Value'], [(0, (0, 0, 0, 1)), (.02, (0, 0, 0, 1))]), mx.inputs[1])
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.2; mr.inputs['From Max'].default_value = .03; mr.inputs['To Min'].default_value = 1; mr.inputs['To Max'].default_value = 0
            nt.links.new(dt.outputs['Value'], mr.inputs['Value']); nt.links.new(mr.outputs[0], mx.inputs[1]); nt.links.new(g, mx.inputs[2]); nt.links.new(mx.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.6
    elif kind in BANDS:
        no = k._noise(nt, n, 2.5, 6); s = nt.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = .09; nt.links.new(no, s.inputs[0]); nt.links.new(z, s.inputs[2])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -.95; mr.inputs['From Max'].default_value = 1.05; nt.links.new(s.outputs[0], mr.inputs['Value']); C = BANDS[kind]
        nt.links.new(k._ramp(nt, mr.outputs[0], [(i/(len(C)-1), k.hexc(h)) for i, h in enumerate(C)]), b.inputs['Base Color'])
    else:
        a, c, d = (k.hexc(h) for h in ROCKY[kind]); no = k._noise(nt, n, 2.3, 9, .62); col = k._ramp(nt, no, [(.34, a), (.5, c), (.68, d)])
        if kind == 'mars':
            ab = nt.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; nt.links.new(z, ab.inputs[0]); s = nt.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY_ADD'; s.inputs[1].default_value = .06; nt.links.new(no, s.inputs[0]); nt.links.new(ab.outputs[0], s.inputs[2])
            mx = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(k._ramp(nt, s.outputs[0], [(.985, (0, 0, 0, 1)), (1., (1,)*4)]), mx.inputs[0]); nt.links.new(col, mx.inputs[1]); mx.inputs[2].default_value = k.hexc('#f3efe9'); col = mx.outputs[0]
        nt.links.new(col, b.inputs['Base Color']); k._bump(nt, b, k._noise(nt, n, 9, 8), .5, .05)
    _m[kind] = m; return m

def _shell(r, color, strength, power, name):
    """Soft rim glow: brightest at the limb, facing side clear."""
    m, nt, b = k._newmat(name); k._blend(m); m.use_transparency_overlap = True if hasattr(m, 'use_transparency_overlap') else None
    if hasattr(m, 'use_backface_culling'): m.use_backface_culling = True
    b.inputs['Base Color'].default_value = k.hexc(color); b.inputs['Emission Color'].default_value = k.hexc(color); b.inputs['Emission Strength'].default_value = strength * .15
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .5
    nt.links.new(k._ramp(nt, lw.outputs['Facing'], [(power, (0, 0, 0, 1)), (.86, (.55,)*3 + (1,)), (1., (0, 0, 0, 1))]), b.inputs['Alpha']); o = k.ball(r, m=m, name=name); o.visible_shadow = False; return o

def _ringmat(g):
    m, nt, b = k._newmat('ring'); c = k.hexc((.88*g, .78*g, .60*g)); b.inputs['Base Color'].default_value = c; b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = .35; return m

def planet(kind='earth', r=1., loc=(0, 0, 0), tilt=None, lean=None, spin=0., face_lon=None, clouds=True, air=True, rings=None):
    """earth moon mars mercury venus jupiter saturn uranus neptune rock. Returns the group to move/anchor.
    Earth and Moon use real maps; the rest are stylised. face_lon: longitude facing the camera (-Y), e.g. 78 for India.
    tilt rolls the axis sideways, lean tips the north pole towards the camera (opens Saturn's rings).
    spin: turns per second (anticlockwise seen from the north, as in reality; use a negative value for Venus)."""
    body = k.ball(r, m=planet_mat(kind), name=kind); body.data.shade_smooth(); parts = [body]
    if len(body.data.polygons) < 2000: s = body.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 2
    lon = 0 if face_lon is None else -90 - face_lon                                  # map centre (lon 0) sits on +X
    k.turn(body, 'Z', [(0, lon), (60, lon + 360*60*spin)], 'linear')
    if kind == 'earth' and clouds:
        m, nt, b = k._newmat('clouds'); k._blend(m); b.inputs['Base Color'].default_value = (1, 1, 1, 1); b.inputs['Roughness'].default_value = 1; tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/r, 1/r, 2.1/r); nt.links.new(tc.outputs['Object'], mp.inputs[0])
        w = nt.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 2.2; w.inputs['Detail'].default_value = 9; w.inputs['Roughness'].default_value = .62; w.inputs['Distortion'].default_value = .7; nt.links.new(mp.outputs[0], w.inputs['Vector'])
        nt.links.new(k._ramp(nt, w.outputs[0], [(.52, (0, 0, 0, 1)), (.72, (.85,)*3 + (1,))]), b.inputs['Alpha']); c = k.ball(r*1.012, m=m, name='clouds'); s = c.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 1; c.visible_shadow = False; k.turn(c, 'Z', [(0, 0), (60, 360*60*spin*1.15 + 40)], 'linear'); parts.append(c)
    if air and kind in ('earth', 'venus', 'mars', 'neptune', 'uranus'): parts.append(_shell(r*1.035, {'earth': '#5aa8ff', 'venus': '#ffe0a0', 'mars': '#ffb48a', 'neptune': '#6f9cff', 'uranus': '#bff2f6'}[kind], 1.6 if kind == 'earth' else .8, .45, 'air'))
    if rings or (rings is None and kind == 'saturn'):
        rnd = random.Random(4); x = 1.25*r
        while x < 2.25*r:
            wd = rnd.uniform(.03, .1)*r
            if not 1.93*r < x < 2.03*r: g = rnd.uniform(.5, 1); parts.append(k.lathe([(x, 0), (x + wd*.93, 0), (x + wd*.93, .004*r), (x, .004*r)], m=_ringmat(g), seg=128, closed=True, name='ring'))
            x += wd
    g = k.group(kind, parts); t = {'earth': 23.4, 'mars': 25.2, 'saturn': 26.7, 'jupiter': 3.1, 'uranus': 97.8, 'neptune': 28.3, 'moon': 6.7}.get(kind, 0) if tilt is None else tilt
    g.rotation_euler = (math.radians(lean if lean is not None else 20 if kind == 'saturn' else 0), math.radians(t), 0); g.location = loc; return g

def sun_star(r=1.5, loc=(0, 0, 0), color='#ffb02e', light=0):
    """Glowing star with corona. light>0 adds a point lamp so planets around it are lit from it (turn the sun lamp down)."""
    m, nt, b = k._newmat('star'); uv, n, z = _latlong(nt); c = k.hexc(color); no = k._noise(nt, n, 7, 9, .7)
    nt.links.new(k._ramp(nt, no, [(.3, k._shade(c, .5)), (.55, c), (.75, k.hexc('#fff0b8'))]), b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.7; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    o = k.ball(r, m=m, name='sun_star'); s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 1; o.visible_shadow = False; g = k.group('star', [o, halo(o, r*2.4, color, .75)]); g.location = loc
    if light:
        l = bpy.data.lights.new('starlight', 'POINT'); l.energy = light; l.shadow_soft_size = r*.5; q = k._link(bpy.data.objects.new('starlight', l)); q.parent = g
    return g

def halo(src, size, color='#ffb02e', density=.7):
    """Soft camera-facing glow around an object (stars, engines, re-entry)."""
    m, nt, b = k._newmat('halo'); k._blend(m); 
    if hasattr(m, 'use_transparency_overlap'): m.use_transparency_overlap = True
    b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = k.hexc(color); b.inputs['Emission Strength'].default_value = 1.4
    tc = nt.nodes.new('ShaderNodeTexCoord'); ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], ln.inputs[0]); nt.links.new(k._ramp(nt, ln.outputs['Value'], [(0, (density,)*3 + (1,)), (.42, (density*.45,)*3 + (1,)), (.7, (density*.1,)*3 + (1,)), (1, (0, 0, 0, 1))]), b.inputs['Alpha'])
    me = bpy.data.meshes.new('halo'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); o = k._link(bpy.data.objects.new('halo', me)); o.scale = (size,)*3; o.location = src.location; o.visible_shadow = False   # starts where src is; parent it or place it yourself if src moves
    c = o.constraints.new('COPY_ROTATION'); o['_cam'] = 1
    @k.on_frame
    def aim(t): c.target = bpy.context.scene.camera
    return o

# ----------------------------------------------------------------- orbits
def ellipse(a, e=0., centre=(0, 0, 0), incl=0., turn=0., n=180):
    """Points of an orbit whose FOCUS is centre (the attracting body), closest point towards +X before turn."""
    b = a * math.sqrt(1 - e*e); R = Euler((math.radians(incl), 0, math.radians(turn))).to_matrix(); return [Vector(centre) + R @ Vector((a*(math.cos(2*math.pi*i/n) - e), b*math.sin(2*math.pi*i/n), 0)) for i in range(n)]

def orbit_line(a, e=0., centre=(0, 0, 0), incl=0., turn=0., width=.008, color='#8fd0ff', dashed=False):
    P = ellipse(a, e, centre, incl, turn); m = k.glow(color, 1.)
    if not dashed: return k.sweep(P, width, m, 6, True, name='orbit')
    return k.group('orbit', [k.sweep(P[i:i+4], width, m, 6, smooth=False) for i in range(0, len(P), 6)])

def in_orbit(o, period, a, e=0., centre=(0, 0, 0), incl=0., turn=0., phase=0., t0=0., face=False):
    """Moves o on a true Kepler orbit: faster when near, slower when far. centre may be an object.
    phase 0..1 at t0. face=True keeps one side to the centre (like the Moon)."""
    R = Euler((math.radians(incl), 0, math.radians(turn))).to_matrix(); b = a * math.sqrt(1 - e*e); o.rotation_mode = 'XYZ'; base = o.rotation_euler.copy()
    @k.on_frame
    def f(t):
        M = 2*math.pi*(((t - t0)/period + phase) % 1); E = M
        for _ in range(12): E -= (E - e*math.sin(E) - M)/(1 - e*math.cos(E))
        c = centre.matrix_world.translation if hasattr(centre, 'matrix_world') else Vector(centre); p = R @ Vector((a*(math.cos(E) - e), b*math.sin(E), 0)); o.location = c + p
        if face: o.rotation_euler = (base.x, base.y, base.z + math.atan2(p.y, p.x))
    return o

def gravity_grid(depth=1.2, width=.9, size=5., n=26, z=-1.4, centre=(0, 0), color='#4db8ff'):
    """Rubber-sheet picture of gravity. It is an analogy: the narration should say so."""
    m = k.glow(color, .7); f = lambda x, y: z - depth/math.sqrt(1 + ((x-centre[0])**2 + (y-centre[1])**2)/width**2); L = [size*(2*i/n - 1) for i in range(n+1)]
    return k.group('grid', [k.sweep([(x, y, f(x, y)) if a else (y, x, f(y, x)) for y in L], .008, m, 4, smooth=False) for a in (0, 1) for x in L])

def cone_shadow(p0, r0, p1, r1, color='#05070f', alpha=.55):
    """Umbra / light cone between two bodies, for eclipses."""
    A, B = Vector(p0), Vector(p1); o = k.cyl(r0, (B-A).length, (0, 0, 0), k.glass(color, alpha), 'Z', 0, r1); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(B-A); o.location = (A+B)/2; o.visible_shadow = False; return o

# --------------------------------------------------------------- hardware
def nozzle(r=.14, loc=(0, 0, 0), color='#6e6a68'):
    """Bell engine, exit at loc, pointing down."""
    p = [(r*(.34 + .66*math.sqrt(i/10)), -r*1.9*i/10) for i in range(11)]; q = [(x - r*.05, h) for x, h in reversed(p)]
    b = k.lathe([(x, h + r*1.9) for x, h in p + q], m=k.metal(color, .35, axis='Z'), closed=True, name='bell'); c = k.cyl(r*.4, r*.8, (0, 0, r*2.25), k.metal('#a8acb2', .3), bevel=r*.05)
    h = [k.ring(r*(.36 + .62*math.sqrt(u)), r*.025, (0, 0, r*1.9*(1-u)), k.metal('#b98552', .4)) for u in (.15, .4, .7, .97)]; g = k.group('engine', [b, c, *h]); g.location = loc; return g

def flame(r=.12, length=1.2, t0=0., t1=99., color='#ff8a1e', core='#fff1c0', vacuum=False, parent=None, loc=(0, 0, 0)):
    """Rocket exhaust pointing down from loc; flickers. vacuum=True spreads wide and faint, as it does in space."""
    out = []; w = 2.6 if vacuum else 1.
    for s, c, st, al in ((1., color, 1.3, .22 if vacuum else .7), (.66, '#ffb52e', 1.7, .3 if vacuum else .85), (.36, core, 2.6, .5 if vacuum else 1.)):
        m, nt, b = k._newmat('flame'); k._blend(m)
        if hasattr(m, 'use_transparency_overlap'): m.use_transparency_overlap = True
        b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = k.hexc(c); b.inputs['Emission Strength'].default_value = st
        tc = nt.nodes.new('ShaderNodeTexCoord'); z = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], z.inputs[0]); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = -.15; mr.inputs['To Max'].default_value = al; nt.links.new(z.outputs['Z'], mr.inputs['Value']); nt.links.new(mr.outputs[0], b.inputs['Alpha'])
        p = [(max(.001, r*s*(1 + (w-1)*u)*(1 - u**(2.2 if not vacuum else 6))**.8), -u) for u in (i/14 for i in range(15))]; o = k.lathe(p, m=m, seg=32, name='flame'); o.visible_shadow = False; out.append((o, s))
    g = k.group('flame', [o for o, _ in out]); g.location = loc
    if parent: g.parent = parent
    @k.on_frame
    def f(t):
        on = t0 <= t <= t1; up = min(1, max(.02, (t - t0)/.25))
        for i, (o, s) in enumerate(out): o.hide_render = not on; j = 1 + .07*math.sin(t*61 + i*2) + .05*math.sin(t*97 + i); o.scale = (1 + .04*math.sin(t*83 + i), 1 + .04*math.sin(t*71), length*(.45 + .55*s)*j*up)
    return g

def rocket(h=4., r=.2, body='#eef0f2', accent='#e8641b', cut=False, engines=5, loc=(0, 0, 0)):
    """Generic two-stage launcher (no real maker's design). Base of the nozzles at z=0. Returns dict of groups:
    all, stage1, inter, stage2, fairL, fairR, payload. cut=True opens the front half: tanks and fuel show."""
    H = h; white = k.paint(body, .12); dark = k.mat('#23252a', .5); acc = k.paint(accent, .15); z1 = .07*H; h1 = .47*H; zi = z1 + h1; hi = .05*H; h2 = .17*H; zf = zi + hi + h2; hf = H - zf; t = r*.06
    def skin(z, L, m): return k.lathe([(r - t, z), (r, z), (r, z + L), (r - t, z + L)], m=m, closed=True, seg=96, name='skin')
    def tank(z, L, c, fuel):
        q = r*.86; d = q*.35; P = [(0, z), (q*.7, z + d*.3), (q, z + d), (q, z + L - d), (q*.7, z + L - d*.3), (0, z + L)]; s = k.lathe(P, m=k.mat(c, .4, 0, .15, 3, .1), seg=64, name='fuel')
        return k.cutaway(s, (4*r, 2*r, 3*H), (0, -r, H/2), color=fuel)[0] if cut else s
    def op(o): return k.cutaway(o, (4*r, 2*r, 3*H), (0, -r, H/2))[0] if cut else o
    s1 = [op(skin(z1, h1, white)), op(skin(z1 + h1*.52, h1*.05, acc))]; s1[1].scale = (1.012, 1.012, 1)
    if cut: s1 += [tank(z1 + h1*.04, h1*.42, '#c98a3a', '#e0a24a'), tank(z1 + h1*.5, h1*.45, '#8fc7ea', '#a9dcf7')]
    for i in range(engines): a = 2*math.pi*i/max(1, engines - 1); q = 0 if i == engines - 1 and engines > 1 else r*.62; s1.append(nozzle(r*.27, (q*math.cos(a) if engines > 1 else 0, q*math.sin(a) if engines > 1 else 0, .07*H - r*.27*2.6 if .07*H > r*.75 else 0)))
    for i in range(4): a = math.pi/4 + i*math.pi/2; f = k.extrude([(0, 0), (r*.95, -r*.25), (r*.95, r*.25), (0, r*1.3)], r*.07, m=dark, axis='Y', name='fin'); f.location = (r*.97*math.cos(a), r*.97*math.sin(a), z1 + r*.1); f.rotation_euler = (0, 0, a); s1.append(f)
    s1.append(k.box((r*.12, r*.1, h1*.9), (r*1.02, .0 if not cut else r*.1, z1 + h1*.5), dark, .003)); s2 = [op(skin(zi + hi, h2, white)), nozzle(r*.42, (0, 0, zi + hi - r*1.05)), k.cyl(r*.9, hf*.32 - r*.76, (0, 0, zf + (hf*.32 - r*.76)/2), k.mat('#3a3d44', .5), r2=r*.2)]     # payload adapter
    if cut: s2 += [tank(zi + hi + h2*.05, h2*.4, '#c98a3a', '#e0a24a'), tank(zi + hi + h2*.5, h2*.44, '#8fc7ea', '#a9dcf7')]
    fp = [(r*1.0, zf), (r*1.12, zf + hf*.1), (r*1.12, zf + hf*.45), (r*.95, zf + hf*.65), (r*.6, zf + hf*.86), (r*.22, zf + hf*.98), (0, zf + hf)]; fi = [(max(0, x - t), z - (t if x < r*.9 else 0)) for x, z in reversed(fp)]; G = {}
    for n, s in (('fairL', -1), ('fairR', 1)): o = k.lathe(fp + fi, m=white, seg=96, closed=True, name=n); G[n] = k.group(n, [k.cutaway(o, (6*r, 6*r, 3*H), (-s*3*r, 0, H/2), color='#c9ccd2')[0]], (s*r, 0, zf))
    if cut: 
        for n in ('fairL', 'fairR'):
            for c in list(G[n].children): k.parent(k.cutaway(c, (4*r, 2*r, 3*H), (0, -r*1.2, H/2))[0], G[n])
    G['stage1'] = k.group('stage1', s1, (0, 0, z1)); G['inter'] = k.group('inter', [op(skin(zi, hi, dark))], (0, 0, zi)); G['stage2'] = k.group('stage2', s2, (0, 0, zi + hi)); G['payload'] = satellite(r*1.0, (0, 0, zf + hf*.32), folded=True)
    G['all'] = k.group('rocket', [G[n] for n in ('stage1', 'inter', 'stage2', 'fairL', 'fairR', 'payload')]); G['all'].location = loc; G['z'] = {'stage1': z1, 'inter': zi, 'stage2': zi + hi, 'fairing': zf}; return G

def satellite(s=.5, loc=(0, 0, 0), folded=False, dish=True):
    """Gold-foil body, blue panels, dish. s = body size. g['panels'] are the panel groups (turn them about Y)."""
    gold = k.mat('#d79a2b', .28, .9, .5, 9/s, .9); B = [k.box((s, s*.8, s*1.1), m=gold, bevel=s*.03), k.box((s*.9, s*.7, s*.06), (0, 0, -s*.58), k.metal(), s*.01), k.cyl(s*.1, s*.2, (0, 0, -s*.66), k.metal('#77716c'), r2=s*.05)]
    pm = k.tiles('#17338c', '#b9c4d6', s*.16, 'XZ', rough=.22); pw = s*(.42 if folded else 1.15)
    for x in (-1, 1):
        n = 1 if folded else 2; B.append(k.box((s*.18, s*.03, s*.03), (x*s*.57, 0, 0), k.metal(), s*.003))
        for i in range(n): B += [k.box((pw*.95, s*.03, s*.8), (x*(s*.66 + pw*(i + .5)), 0, 0), pm, s*.005), k.boxes([((x*(s*.66 + pw*(i + .5)), 0, q*s*.41), (pw*.97, s*.05, s*.03)) for q in (-1, 1)], k.metal())]
    if dish: d = [(s*.36*u, s*.16*u*u) for u in (i/8 for i in range(9))]; o = k.lathe(d + [(x, h - s*.012) for x, h in reversed(d)], m=k.mat('#f2f2ee', .4, 0, .05, 2, 0), name='dish'); o.rotation_euler = (math.radians(90), 0, 0); o.location = (0, -s*.42, s*.15); B += [o, k.sweep([(0, -s*.42, s*.15), (0, -s*.68, s*.15)], s*.012, k.metal(), smooth=False), k.ball(s*.035, (0, -s*.69, s*.15), k.metal())]
    g = k.group('satellite', B); g.location = loc; return g

def capsule(s=.6, loc=(0, 0, 0), shield=True):
    """Generic crew capsule, blunt heat shield down. s = base radius."""
    b = k.lathe([(0, .1*s), (.98*s, .1*s), (1.*s, .2*s), (.42*s, 1.35*s), (.36*s, 1.42*s), (0, 1.42*s)], m=k.mat('#cfd0d0', .45, .2, .45, 4/s, .3), seg=96, bevel=.01*s); P = [b, k.ring(.4*s, .03*s, (0, 0, 1.42*s), k.metal())]
    if shield: P.append(k.lathe([(0, -.12*s), (.5*s, -.07*s), (.85*s, .02*s), (1.02*s, .12*s), (1.0*s, .19*s), (0, .15*s)], m=k.mat('#3a2a22', .85, 0, .6, 6/s, .7), seg=96))
    for a in (-.45, .45): x, y = math.sin(a), -math.cos(a); w = k.box((.2*s, .05*s, .22*s), (.69*s*x, .69*s*y, .78*s), k.mat('#0e1420', .1, 0, 0, 1, 0), .03*s); w.rotation_euler = (math.radians(-27), 0, a); P.append(w)
    P.append(k.bolts(k.circle_pts(.965*s, 28, 'Z', (0, 0, .225*s)), .012*s, .012*s)); g = k.group('capsule', P); g.location = loc; return g

def plasma(cap, s=.6, t0=0., t1=99., speed=1.6):
    """Re-entry glow under a capsule and streaks past it (motion is towards -Z)."""
    m = k.glow('#ff6a1e', 1.8); q = k.lathe([(0, -.2*s), (.6*s, -.14*s), (1.*s, -.02*s), (1.1*s, .14*s), (1.0*s, .0), (.6*s, -.1*s), (0, -.15*s)], m=m, name='plasma'); q.visible_shadow = False; h = halo(q, s*2.1, '#ff7a2a', .75); h.location = (0, 0, -.05*s)
    for o in (q, h): o.parent = cap; k.show(o, t0, t1)
    r = random.Random(2); mm = k.glow('#ffc27a', 1.5); L = []
    for i in range(46): o = k.box((.012*s, .012*s, .5*s), (0, 0, 0), mm, 0); o.parent = cap; o.visible_shadow = False; L.append((o, r.uniform(0, 6.28), r.uniform(.98, 1.35), r.random(), r.uniform(.8, 1.3)))
    @k.on_frame
    def f(t):
        for o, a, R, ph, v in L: u = (t*speed*v + ph) % 1; w = R*s*(1 + .35*u); o.hide_render = not t0 <= t <= t1; o.location = (w*math.cos(a), w*math.sin(a), s*(-.1 + 3.4*u)); o.scale = (1 - u*.8,)*2 + (1 - u*.5,)

def astronaut(loc=(0, 0, 0), face=0, scale=1.):
    """Suited figure built on Person, so pose/reach/walk work. No faces needed: gold visor."""
    p = k.Person(loc, face, shirt='#e9eaec', lower='#e9eaec', style='pants', skin_c='#dfe1e4', hair='#e9eaec', moustache=False, hair_style='bald', features=False, scale=scale); w = k.mat('#eceef0', .6, 0, .12, 5, .1)
    P = [k.ball(.175, (0, 0, .2), w, (1, 1.05, 1.05)), k.ball(.142, (0, -.062, .2), k.metal('#e0a030', .08, False), (.95, .95, .85))]
    for o in P: o.parent = p.j['neck']
    for o in (k.box((.38, .2, .56), (0, .2, .26), w, .05), k.box((.2, .07, .15), (0, -.15, .24), k.mat('#c5c9ce', .5), .015), k.box((.04, .02, .02), (-.05, -.19, .27), k.plastic('#d8322a'), .003), k.box((.04, .02, .02), (.04, -.19, .22), k.plastic('#2f6fd0'), .003)): o.parent = p.j['spine']
    for n in 'LR':
        for par, L, q in (('sh', .27, .062), ('el', .2, .056), ('hip', .4, .088), ('kn', .37, .078)): o = k.loft([(.02, q*.8, q*.8), (-.04, q, q), (-L*.6, q*1.02, q*1.02), (-L, q*.88, q*.88)], m=w); o.parent = p.j[par + n]
        o = k.ball(.075, (0, -.045, -.425), k.mat('#c9ccd0', .7), (.85, 1.7, .75)); o.parent = p.j['kn' + n]
        for par, z in (('sh', -.28), ('el', -.2), ('hip', -.4), ('kn', -.36)): o = k.ring(.06 if par in ('sh', 'el') else .078, .016, (0, 0, z), w); o.parent = p.j[par + n]
    return p

def surface(kind='moon', size=40., craters=60, seed=5, z=0., keep_flat=2.):
    """Walkable ground with real crater geometry. kind moon|mars. Within keep_flat of the origin it stays nearly level (z)."""
    import numpy as np
    r = random.Random(seed); n = 260; g = np.linspace(-1, 1, n); X, Y = np.meshgrid(np.sign(g)*np.abs(g)**1.7*size, np.sign(g)*np.abs(g)**1.7*size); Z = np.zeros_like(X)
    for i in range(7): f = .12*1.8**i; a = .5/1.9**i; p, q = r.uniform(0, 6), r.uniform(0, 6); th = r.uniform(0, 3); Z += a*np.sin(f*(X*math.cos(th) + Y*math.sin(th)) + p)*np.cos(f*(Y*math.cos(th) - X*math.sin(th)) + q)
    for _ in range(craters):
        R = size*.012*(1 + 9*r.random()**4); cx, cy = r.uniform(-1, 1)*size*.75, r.uniform(-1, 1)*size*.75; d = np.hypot(X - cx, Y - cy)/R; Z += R*np.where(d < 1, .32*(d*d - 1) + .1, .1*np.exp(-((d - 1)/.35)**2)*(d < 3))
    D = np.hypot(X, Y); Z *= np.clip((D - keep_flat*.6)/keep_flat, .06, 1); F = [(j*n+i, j*n+i+1, (j+1)*n+i+1, (j+1)*n+i) for j in range(n-1) for i in range(n-1)]
    m = k.mat('#8f8d8a', 1., 0, .35, .8, .9) if kind == 'moon' else k.mat('#b4552a', 1., 0, .45, .7, .9); o = k._obj('surface', np.stack([X.ravel(), Y.ravel(), Z.ravel() + z], 1).tolist(), F, m, True, 180); o.data.shade_smooth()
    ax = X[0]; hz = lambda x, y: float(Z[np.abs(ax - y).argmin(), np.abs(ax - x).argmin()]) + z
    k.rocks([(x, y, hz(x, y)) for x, y, _ in k.scatter(500, (-7, 7), (-4, 9), z, seed)], .05, *(('#55534f', '#a5a29c') if kind == 'moon' else ('#5a2413', '#b9683f')), vary=.8, seed=seed); return o

def launch_tower(h=4.6, loc=(-.75, .25, 0), color='#b5382a'):
    """Lattice service tower with arms, plus a pad under the rocket at the origin."""
    x, y, z = loc; w = .36; m = k.paint(color, .3); V = []; n = int(h/.36); S = []
    for a in (-1, 1):
        for b in (-1, 1): V.append(((x + a*w/2, y + b*w/2, z + h/2), (.035, .035, h)))
    for i in range(n + 1):
        for a in (-1, 1): V += [((x, y + a*w/2, z + i*h/n), (w, .022, .022)), ((x + a*w/2, y, z + i*h/n), (.022, w, .022))]
        if i < n: q = 1 if i % 2 else -1; S += [[(x - q*w/2, y + b*w/2, z + i*h/n), (x + q*w/2, y + b*w/2, z + (i+1)*h/n)] for b in (-1, 1)]
    A = [k.boxes([((x + .27, y - .1, z + h*u), (.5, .07, .07)) for u in (.45, .68, .88)], k.metal('#9aa0a8'))]
    return k.group('tower', [k.boxes(V, m), *[k.sweep(s, .009, m, 4, smooth=False) for s in S], *A]), k.group('pad', [k.box((2.6, 2.2, .3), (-.2, 0, z - .17), k.concrete(), .03), k.tube(.36, .25, .1, (0, 0, z + .0), k.metal('#5d6168'))])

def black_hole(r=.8, loc=(0, 0, 0)):
    """Stylised: dark sphere, bright ring, spinning disc with the bent-light arch. Not a simulation; say 'artist's view'."""
    d = k.ball(r, m=k.mat('#000000', 1, 0, 0, 1, 0)); b = k.glow('#000000', 0); q = next(n for n in b.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); q.inputs['Roughness'].default_value = 1; q.inputs['Specular IOR Level'].default_value = 0; d.data.materials[0] = b; P = [d]; m, nt, bs = k._newmat('disc'); k._blend(m); tc = nt.nodes.new('ShaderNodeTexCoord'); L = nt.nodes.new('ShaderNodeVectorMath'); L.operation = 'LENGTH'; nt.links.new(tc.outputs['Object'], L.inputs[0]); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 1.35*r; mr.inputs['From Max'].default_value = 3.1*r; nt.links.new(L.outputs['Value'], mr.inputs['Value'])
    n = nt.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = '2D'; c = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(L.outputs['Value'], c.inputs[0]); n.inputs['Scale'].default_value = 7/r; n.inputs['Detail'].default_value = 5; nt.links.new(c.outputs[0], n.inputs['Vector']); bs.inputs['Base Color'].default_value = (0, 0, 0, 1); bs.inputs['Emission Strength'].default_value = 1.8
    nt.links.new(k._ramp(nt, mr.outputs[0], [(0, k.hexc('#fff2cf')), (.3, k.hexc('#ffb347')), (1, k.hexc('#8c2a0a'))]), bs.inputs['Emission Color']); mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(k._ramp(nt, mr.outputs[0], [(0, (1,)*4), (.6, (.75,)*3 + (1,)), (1, (0, 0, 0, 1))]), mu.inputs[0]); nt.links.new(k._ramp(nt, n.outputs[0], [(.3, (.35,)*3 + (1,)), (.6, (1,)*4)]), mu.inputs[1]); nt.links.new(mu.outputs[0], bs.inputs['Alpha'])
    P.append(k.lathe([(1.35*r, 0), (3.1*r, 0), (3.1*r, .002), (1.35*r, .002)], m=m, seg=128, closed=True)); P[-1].visible_shadow = False; a = k.lathe([(1.07*r, 0), (1.2*r, 0), (1.2*r, .002), (1.07*r, .002)], m=k.glow('#ffd79a', 1.6), axis='Y', seg=96, closed=True); P.append(a); g = k.group('black_hole', P); g.location = loc; return g
