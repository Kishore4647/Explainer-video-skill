"""env - full environments in layers: near, middle, far, light, life. In scene.py:  import env as ev
Each function builds surroundings only; put your own subject in front of them. Change the numbers, colours and seeds for every video."""
import math, random
import bpy
from mathutils import Vector, Matrix, Euler
import mk as k, space as sp

def _emit(name, color, strength):
    m, nt, b = k._newmat(name); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = k.hexc(color); b.inputs['Emission Strength'].default_value = strength; return m
def _math(nt, op, *a):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op
    for i, x in enumerate(a):
        if isinstance(x, (int, float)): n.inputs[i].default_value = x
        else: nt.links.new(x, n.inputs[i])
    return n.outputs[0]
def _map(nt, vec, scale=(1, 1, 1), loc=(0, 0, 0)):
    n = nt.nodes.new('ShaderNodeMapping'); n.inputs['Scale'].default_value = scale; n.inputs['Location'].default_value = loc; nt.links.new(vec, n.inputs[0]); return n.outputs[0]
def _mix(nt, f, a, b, mode='MIX'):
    n = nt.nodes.new('ShaderNodeMixRGB'); n.blend_type = mode
    for i, x in enumerate((f, a, b)):
        if hasattr(x, 'links') or hasattr(x, 'is_output'): nt.links.new(x, n.inputs[i])
        else: n.inputs[i].default_value = x
    return n.outputs[0]

# ------------------------------------------------------------------ space
def space(sun_from=-60, sun_up=14, band=(.45, .25, .86), glow='#6d7fd0', warm='#d79a6a', amount=1., fill=.06, stars=2600, energy=4.5, seed=3, ground=False):
    """Deep space with a galaxy band, coloured gas clouds and stars of many sizes. band = direction the galaxy band is perpendicular to.
    amount scales gas and band; glow/warm are their colours. ground=True keeps the lower half dark, for a night sky over land."""
    sp.deep_space(sun_from, sun_up, energy, 0, 0, fill, seed); w = bpy.context.scene.world; nt = w.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD'); tc = nt.nodes.new('ShaderNodeTexCoord'); g = tc.outputs['Generated']; B = Vector(band).normalized()
    d = nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = B; nt.links.new(g, d.inputs[0]); warp = _math(nt, 'MULTIPLY_ADD', k._noise(nt, _map(nt, g, loc=(seed, 0, 0)), 2.2, 6, .6), .5, -.25)
    dist = _math(nt, 'ABSOLUTE', _math(nt, 'ADD', d.outputs['Value'], warp)); core = k._ramp(nt, dist, [(0, (1,)*4), (.1, (.42,)*3 + (1,)), (.38, (0, 0, 0, 1))]); gas = k._ramp(nt, k._noise(nt, _map(nt, g, loc=(0, seed*1.7, 3)), 3.1, 10, .66), [(.36, (0, 0, 0, 1)), (.72, (1,)*4)])
    lanes = k._ramp(nt, k._noise(nt, _map(nt, g, loc=(5, seed, 1)), 5.5, 9, .7), [(.42, (.12,)*3 + (1,)), (.6, (1,)*4)]); col = _mix(nt, k._ramp(nt, k._noise(nt, _map(nt, g, loc=(9, 2, seed)), 1.6, 4), [(.38, (0, 0, 0, 1)), (.62, (1,)*4)]), k.hexc(glow), k.hexc(warm))
    c = _mix(nt, 1., _mix(nt, 1., _mix(nt, 1., core, gas, 'MULTIPLY'), lanes, 'MULTIPLY'), col, 'MULTIPLY')
    if ground: z = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(g, z.inputs[0]); c = _mix(nt, 1., c, k._ramp(nt, z.outputs['Z'], [(.0, (0, 0, 0, 1)), (.06, (1,)*4)]), 'MULTIPLY')
    old = out.inputs[0].links[0].from_socket; e = nt.nodes.new('ShaderNodeBackground'); nt.links.new(c, e.inputs[0]); lp = nt.nodes.new('ShaderNodeLightPath'); nt.links.new(_math(nt, 'MULTIPLY', lp.outputs['Is Camera Ray'], .62 * amount), e.inputs[1])
    a = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(old, a.inputs[0]); nt.links.new(e.outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], out.inputs[0])
    r = random.Random(seed); O = [([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])]; T = []
    while len(T) < stars:
        v = Vector([r.gauss(0, 1) for _ in range(3)]).normalized()
        if r.random() > .3 + .7*math.exp(-(v.dot(B)/.28)**2) or ground and v.z < .02: continue
        T.append((0, Matrix.Translation(v * 380) @ Matrix.Scale(.17 + .3*r.random()**3 + (.75*r.random() if r.random() < .018 else 0), 4), r.random()))
    m, n2, b = k._newmat('stars'); at = n2.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'var'; n2.links.new(k._ramp(n2, at.outputs['Fac'], [(0, k.hexc('#ffb98a')), (.25, k.hexc('#fff1dc')), (.7, k.hexc('#ffffff')), (1, k.hexc('#9dbcff'))]), b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.6; b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    k.merged(O, T, m, 'stars').visible_shadow = False

def dust(n=70, box=((-3, 3), (-3, 2), (-2, 2)), size=.006, drift=(-.25, 0, .02), seed=2, color='#cfd8ff'):
    """Specks close to the camera that slide past: the near layer that makes an empty space shot feel deep."""
    r = random.Random(seed); m = _emit('dust', color, .55); P = [([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)])]
    o = k.merged(P, [(0, Matrix.Translation([r.uniform(*b) for b in box]) @ Matrix.Scale(size * r.uniform(.4, 1.5), 4), r.random()) for _ in range(n)], m, 'dust'); o.visible_shadow = False; d = bpy.context.scene; k.move(o, 0, 10, Vector(drift) * 10, 'linear'); return o

def sun_surface(r=6., loc=(0, 0, 0), loops=7, seed=4, face=(0, -1, .25)):
    """The Sun seen close: boiling cells, dark spots, glowing arches on the edge facing `face`, wide corona. Lights the scene warmly itself."""
    m, nt, b = k._newmat('sun_close'); uv, n, z = sp._latlong(nt); w = nt.nodes.new('ShaderNodeTexNoise'); w.noise_dimensions = '4D'; w.inputs['Scale'].default_value = 5; w.inputs['Detail'].default_value = 8; w.inputs['Roughness'].default_value = .62; w.inputs['Distortion'].default_value = .9; nt.links.new(n, w.inputs['Vector'])
    v = nt.nodes.new('ShaderNodeTexVoronoi'); v.voronoi_dimensions = '4D'; v.inputs['Scale'].default_value = 34; nt.links.new(n, v.inputs['Vector'])
    for q, sp_ in ((w, .10), (v, .5)): k.key(nt, f'nodes["{q.name}"].inputs[{list(q.inputs).index(q.inputs["W"])}].default_value', [(0, 0.), (20, 20*sp_)], 'linear')
    f = _math(nt, 'SUBTRACT', _math(nt, 'MULTIPLY', w.outputs[0], 1.25), _math(nt, 'MULTIPLY', v.outputs['Distance'], .3)); nt.links.new(k._ramp(nt, f, [(.22, k.hexc('#4a0d02')), (.36, k.hexc('#c33a06')), (.5, k.hexc('#ff7a12')), (.64, k.hexc('#ffb63a')), (.8, k.hexc('#fff3c0'))]), b.inputs['Emission Color'])
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = .3; nt.links.new(_math(nt, 'SUBTRACT', 1.55, _math(nt, 'MULTIPLY', lw.outputs['Facing'], .75)), b.inputs['Emission Strength']); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Specular IOR Level'].default_value = 0.
    o = k.ball(r, m=m, name='sun'); s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 2; o.visible_shadow = False; G = [o, sp.halo(o, r*1.75, '#ff8a22', .8)]; G[1].location = (0, 0, 0); rnd = random.Random(seed); F = Vector(face).normalized(); hot = _emit('loop', '#ff9a3a', 2.4)
    for i in range(loops):                                                  # arches of plasma standing on the limb
        t = (F.cross(Vector((0, 0, 1))).normalized() * math.cos(a := rnd.uniform(-.2, 3.3)) + Vector((0, 0, 1)) * math.sin(a)).normalized(); side = t.cross(F).normalized(); h = r*rnd.uniform(.05, .16); wd = h*rnd.uniform(.9, 1.7); lean_ = rnd.uniform(-.5, .5)
        for j in range(3): q = 1 - rnd.uniform(.05, .13)*j; G.append(k.sweep([t*(r*.98 + h*q*math.sin(u*math.pi/18)**.8 + h*.06*math.sin(u*1.3 + j)) + side*(wd*q*math.cos(u*math.pi/18) + lean_*h*math.sin(u*math.pi/18)) + F*(.012*r*j) for u in range(19)], r*(.006, .0035, .0022)[j], hot, 6, name='loop'))
    g = k.group('sun_close', G); g.location = loc; return g

def spark(size=.05, trail=1.2, direction=(1, 0, 0), color='#ffd873'):
    """A small packet of light with a streak behind it: something to follow through a journey. Move the returned group."""
    d = Vector(direction).normalized(); m = _emit('spark', '#fffbe8', 9); core = k.ball(size*.42, m=m, name='spark'); H = sp.halo(core, size*3.2, color, .85); H.location = (0, 0, 0); G = [core, H]
    mt, nt, b = k._newmat('trail'); k._blend(mt); b.inputs['Base Color'].default_value = (0, 0, 0, 1); b.inputs['Emission Color'].default_value = k.hexc(color); b.inputs['Emission Strength'].default_value = 3.; at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'var'; nt.links.new(at.outputs['Fac'], b.inputs['Alpha'])
    N, S = 14, 10; V, Fc, A = [], [], []; u = d.orthogonal().normalized(); v = d.cross(u)
    for i in range(N + 1):
        q = i/N; rr = size*.34*(1 - q)**.7 + 1e-4
        for j in range(S): a = 2*math.pi*j/S; V.append(tuple(-d*trail*q + u*rr*math.cos(a) + v*rr*math.sin(a))); A.append(.6*(1 - q)**2)
    Fc = [(i*S+j, i*S+(j+1) % S, (i+1)*S+(j+1) % S, (i+1)*S+j) for i in range(N) for j in range(S)]; t = k._obj('trail', V, Fc, mt); at_ = t.data.attributes.new('var', 'FLOAT', 'POINT'); at_.data.foreach_set('value', A); t.visible_shadow = False; core.visible_shadow = False; G.append(t); return k.group('light', G)

def gas_giant(kind='jupiter', r=2., loc=(0, 0, 0), storm=True, spin=.01, tilt=3., lean=0., rings=False, storm_lon=0., colors=None):
    """Large banded planet with torn cloud edges, streaks and an oval storm, for close shots where space.planet() looks too plain. rings: broad detailed ring disc."""
    m, nt, b = k._newmat(kind); uv, n, z = sp._latlong(nt); b.inputs['Roughness'].default_value = .9; C = colors or sp.BANDS[kind]
    st = k._noise(nt, _map(nt, n, (1.6, 1.6, 9)), 2.4, 10, .66); sw = nt.nodes.new('ShaderNodeTexNoise'); sw.inputs['Scale'].default_value = 7; sw.inputs['Detail'].default_value = 7; sw.inputs['Distortion'].default_value = 2.4; nt.links.new(_map(nt, n, (1, 1, 2.6)), sw.inputs['Vector'])
    y = _math(nt, 'ADD', z, _math(nt, 'ADD', _math(nt, 'MULTIPLY_ADD', st, .11, -.055), _math(nt, 'MULTIPLY_ADD', sw.outputs[0], .09, -.045))); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = -1; mr.inputs['From Max'].default_value = 1; nt.links.new(y, mr.inputs['Value'])
    seq = C if len(C) > 8 else (C * 3)[:13]; col = k._ramp(nt, mr.outputs[0], [(i/(len(seq)-1), k.hexc(h)) for i, h in enumerate(seq)]); col = _mix(nt, k._ramp(nt, st, [(.45, (0, 0, 0, 1)), (.75, (.4,)*3 + (1,))]), col, k.hexc('#fff6e6'))
    if storm:
        a = math.radians(-90 + storm_lon); c = Vector((math.cos(a)*.92, math.sin(a)*.92, -.36)); s = nt.nodes.new('ShaderNodeVectorMath'); s.operation = 'SUBTRACT'; s.inputs[1].default_value = c; nt.links.new(n, s.inputs[0]); l = nt.nodes.new('ShaderNodeVectorMath'); l.operation = 'LENGTH'; nt.links.new(_map(nt, s.outputs[0], (4.6, 4.6, 8.8)), l.inputs[0]); q = _math(nt, 'ADD', l.outputs['Value'], _math(nt, 'MULTIPLY_ADD', sw.outputs[0], .35, -.17))
        col = _mix(nt, k._ramp(nt, q, [(.8, (1,)*4), (1., (0, 0, 0, 1))]), col, k._ramp(nt, q, [(p_, k.hexc(h_)) for p_, h_ in zip((0, .4, .62, .8), ('#8f2f14', '#c4552c', '#a63f1d', '#f3dcc0') if kind in ('jupiter', 'saturn') else ('#0f2358', '#16357f', '#1c4296', '#a9c8f4'))]))
    nt.links.new(col, b.inputs['Base Color']); o = k.ball(r, m=m, name=kind); s = o.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 2; o.data.shade_smooth(); k.turn(o, 'Z', [(0, 0), (60, 360*60*spin)], 'linear'); P = [o, sp._shell(r*1.02, '#ffe2bd' if kind in ('jupiter', 'saturn', 'venus') else '#7fa6ff', .8, .5, 'air')]
    if rings:
        mm, n3, bb = k._newmat('rings'); k._blend(mm); tc = n3.nodes.new('ShaderNodeTexCoord'); ln = n3.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; n3.links.new(tc.outputs['Object'], ln.inputs[0]); u = _math(n3, 'DIVIDE', _math(n3, 'SUBTRACT', ln.outputs['Value'], 1.24*r), 1.08*r); cb = n3.nodes.new('ShaderNodeCombineXYZ'); n3.links.new(u, cb.inputs[0]); fine = k._noise(n3, cb.outputs[0], 46, 6, .75)
        a_ = k._ramp(n3, u, [(0, (0, 0, 0, 1)), (.03, (.22,)*3 + (1,)), (.24, (.38,)*3 + (1,)), (.27, (.92,)*3 + (1,)), (.62, (.97,)*3 + (1,)), (.635, (.04,)*3 + (1,)), (.7, (.05,)*3 + (1,)), (.715, (.8,)*3 + (1,)), (.93, (.7,)*3 + (1,)), (.95, (0, 0, 0, 1))]); f_ = k._ramp(n3, fine, [(.35, (.35,)*3 + (1,)), (.6, (1,)*4)]); n3.links.new(_mix(n3, 1., a_, f_, 'MULTIPLY'), bb.inputs['Alpha'])
        cc = k._ramp(n3, fine, [(.3, k.hexc('#8d7857')), (.5, k.hexc('#d8c092')), (.7, k.hexc('#f5e6c4'))]); n3.links.new(cc, bb.inputs['Base Color']); n3.links.new(cc, bb.inputs['Emission Color']); bb.inputs['Emission Strength'].default_value = .28; bb.inputs['Roughness'].default_value = .9
        N = 192; V = [(rr*math.cos(2*math.pi*i/N), rr*math.sin(2*math.pi*i/N), 0) for rr in (1.24*r, 2.32*r) for i in range(N)]; P.append(k._obj('rings', V, [(i, (i+1) % N, N + (i+1) % N, N + i) for i in range(N)], mm, False))
    g = k.group(kind + '_g', P); g.rotation_euler = (math.radians(lean), math.radians(tilt), 0); g.location = loc; return g

def asteroids(n=26, far=260, box=((-7, 7), (-2, 9), (-2.6, 2.6)), size=(.08, .42), seed=6, keep=None, drift=(.12, 0, 0)):
    """Rocks of every size that tumble, plus a haze of tiny distant ones. keep = (point, radius) stays free for the subject."""
    r = random.Random(seed); G = []
    ma = k.mat('#6d6259', .95, 0, .7, 5, .9)
    for i in range(n):
        for _ in range(60):
            p = Vector([r.uniform(*b) for b in box])
            if not keep or (p - Vector(keep[0])).length > keep[1]: break
        s = size[0] + (size[1] - size[0]) * r.random()**2.2; o = k.ball(s, (0, 0, 0), ma, (1, r.uniform(.6, .9), r.uniform(.55, .85)), 'asteroid'); k.bake(o); O = Vector([r.uniform(0, 50) for _ in range(3)])
        from mathutils import noise
        for v in o.data.vertices: q = v.co / s; v.co *= 1 + .34*noise.fractal(q*1.1 + O, 1., 2., 4) - .16*max(0, noise.noise(q*2.6 + O))
        o.location = p; w = Vector([r.uniform(-1, 1) for _ in range(3)]); k.key(o, 'rotation_euler', [(0, w*3), (10, w*3 + w*r.uniform(1, 5))], 'linear'); k.key(o, 'location', [(0, p), (10, p + Vector(drift)*10*r.uniform(.5, 1.5))], 'linear'); G.append(o)
    if not far: return G
    pts = [(r.uniform(-30, 30), r.uniform(14, 60), r.gauss(0, 2.4)) for _ in range(far)]; q = k.rocks(pts, .22, '#4c443d', '#a8998a', .7, seed, 'far_rocks'); G.append(q); return G

# ----------------------------------------------------------------- ground
def _houses(row, seed, lit, z=0.):
    r = random.Random(seed); C = ['#d8a48f', '#c9b58a', '#9fb6b0', '#c98f6a', '#b9a7c4', '#d9c9a3', '#8fa6bf']
    for x, y, w, fl in row: k.building((x, y, z), w, 5, fl, r.choice(C), r.choice(['#b9ab92', '#9c8f7c']), seed=r.randint(0, 99))
    if lit:
        m = _emit('window', '#ffc46b', 1.6); k.boxes([((x - w/2 + w*(c + .5)/max(2, int(w/1.7)), y - 2.545, z + f*2.9 + 1.595), (.7, .03, 1.08)) for x, y, w, fl in row for f in range(fl) for c in range(max(2, int(w/1.7))) if r.random() < .3], m, name='windows')

def boulders(points, size=.5, color='#8a4a30', seed=1, sink=.3):
    """Natural bumpy rocks with flat broken sides, for the foreground. points = [(x, y, z, scale)]. (k.rocks is for small scattered stones: enlarged it looks like boxes.)"""
    from mathutils import noise
    r = random.Random(seed); m = k.mat(color, .95, 0, .7, 4, .9); G = []
    for x, y, z, sc in points:
        s = size*sc; o = k.ball(1, (0, 0, 0), m, (1, r.uniform(.65, .95), r.uniform(.5, .8)), 'boulder'); k.bake(o); O = Vector([r.uniform(0, 50) for _ in range(3)]); cuts = [(Vector((r.gauss(0, 1), r.gauss(0, 1), r.uniform(-.2, 1))).normalized(), r.uniform(.45, .7)) for _ in range(7)]
        md = o.modifiers.new('d', 'SUBSURF'); md.subdivision_type = 'SIMPLE'; md.levels = md.render_levels = 1; k.bake(o)
        for v in o.data.vertices:
            q = v.co.copy(); c = q*(1 + .22*noise.fractal(q*1.2 + O, 1., 2., 5))
            for d, h in cuts:
                e = c.dot(d) - h
                if e > 0: c -= d*e*.88
            v.co = c*s*(1 + .05*noise.fractal(q*5 + O, 1., 2., 4))
        o.location = (x, y, z + s*(.6 - sink)); o.rotation_euler = (0, 0, r.uniform(0, 6.28)); G.append(o)
    return G

def no_shadow(o):
    """Stop an object and everything in it from casting shadows, for example a small moon or satellite that would print a black dot on the planet behind it."""
    for q in [o] + list(o.children_recursive): q.visible_shadow = False
    return o

def birds(n=7, start=(-9, 30, 9), to=(12, 34, 12), dur=6., size=.42, spread=3., color='#1b1a22', seed=2):
    """A loose flock crossing the sky with beating wings."""
    r = random.Random(seed); m = k.mat(color, .9, 0, 0, 1, 0); G = []; d = (Vector(to) - Vector(start)).normalized(); yaw = math.atan2(d.y, d.x)
    for i in range(n):
        s = size*r.uniform(.8, 1.15); body = k.ball(s*.13, (0, 0, 0), m, (2.6, .8, .8), 'bird'); W = [k._obj('wing', [(-.18*s, 0, 0), (.16*s, 0, 0), (.06*s, q*.55*s, .03*s), (-.16*s, q*.5*s, .02*s), (-.12*s, q*1.05*s, 0)], [(0, 1, 2, 3), (3, 2, 4)], m, False) for q in (1, -1)]
        g = k.group('bird_g', [body] + W); off = Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.5, .5)))*spread; g.rotation_euler = (0, 0, yaw); k.key(g, 'location', [(0, Vector(start) + off), (dur, Vector(to) + off*r.uniform(.8, 1.2))], 'linear'); f, ph = r.uniform(2.6, 3.4), r.uniform(0, 6)
        k.on_frame(lambda t, W=W, f=f, ph=ph: [setattr(w, 'rotation_euler', (q*(.12 + .62*math.sin(2*math.pi*f*t + ph)), 0, 0)) for w, q in zip(W, (1, -1))]); G.append(g)
    return G

def terrace(light='night', seed=5, sun_from=150, wide=5.5, things=True, height=3.5, wash=0.):
    """Flat roof of a south Indian house (floor at z=0), with parapet, water tank, washing line and plants; around it a neighbourhood of roofs, palms, wires and far hills.
    wash moves the washing line sideways (None removes it: cloth right behind a raised hand hides the hand).
    light: night (stars, lit windows) or dawn. The open side looks towards +Y."""
    r = random.Random(seed); H = height
    if light == 'night': space(sun_from, 30, band=(.75, -.35, .55), amount=1.25, fill=.16, stars=2400, energy=.55, seed=seed, ground=True)
    else: k.sky('golden' if light == 'dawn' else light, sun_from=sun_from, clouds=.5)
    k.ground(k.mat('#3c3a30' if light == 'night' else '#7a6a4c', 1, 0, .7, .5, .6), 260, -H); fl = k.box((wide*2, wide*1.7, .3), (0, 0, -.15), k.tiles('#b98a68', '#7d5c47', .42, rough=.95), .01, 'floor'); wl = k.plaster('#cfc3ab'); t = .16; h = .92
    k.boxes([((0, wide*.85, h/2), (wide*2, t, h)), ((-wide, 0, h/2), (t, wide*1.7, h)), ((wide, 0, h/2), (t, wide*1.7, h))], wl, .015, 'parapet'); k.boxes([((0, wide*.85, h + .04), (wide*2 + .1, t + .12, .08)), ((-wide, 0, h + .04), (t + .12, wide*1.7, .08)), ((wide, 0, h + .04), (t + .12, wide*1.7, .08))], k.plaster('#a5563c'), .015, 'coping')
    if things:
        x = -wide*.72; y = wide*.5; k.boxes([((x + a*.45, y + b*.45, .45), (.12, .12, .9)) for a in (-1, 1) for b in (-1, 1)], k.concrete()); k.lathe([(0, .92), (.62, .92), (.64, .98), (.62, 1.2), (.64, 1.24), (.62, 1.5), (.64, 1.54), (.6, 1.75), (.28, 1.95), (.26, 2.05), (0, 2.05)], (x, y, 0), k.plastic('#1b1d22'), name='tank'); k.sweep([(x + .6, y, 1.05), (x + .85, y, 1.05), (x + .85, y, .1), (x + .85, y - 2.5, .1)], .025, k.plastic('#3a6ea5'))
        for i in range(4): px = wide*.5 + i*.52; q = wide*.72; k.lathe([(0, 0), (.13, 0), (.19, .3), (.21, .3), (.21, .34), (0, .34)], (px, q, 0), k.mat('#a4522f', .9, 0, .4, 5, .3), name='pot'); k.grass([(px + r.uniform(-.09, .09), q + r.uniform(-.09, .09), .33) for _ in range(9)], .42, '#24501c', '#5f9a3a', 7, seed + i)
        if wash is not None:
            pz = [(-wide*.35 + wash, wide*.7), (wide*.32 + wash, wide*.7)]; [k.cyl(.025, 2.1, (a, b, 1.05), k.metal('#8a8f96')) for a, b in pz]; ln = [Vector((pz[0][0] + (pz[1][0]-pz[0][0])*i/12, pz[0][1], 2.02 - .16*math.sin(math.pi*i/12))) for i in range(13)]; k.sweep(ln, .006, k.rubber('#d0d0d0'), 5)
            for i, c in ((3, '#b83b3b'), (5, '#e0d6bf'), (7, '#2f6f8f'), (9, '#d9a02e')):
                w, dr = .52, r.uniform(.6, .95); V, F = [], []; n = 8
                for a in range(n + 1):
                    for b in range(n + 1): V.append((ln[i].x + (a/n - .5)*w, ln[i].y + .025*math.sin(a*1.7 + i)*b/n, ln[i].z - dr*b/n))
                o = k._obj('washing', V, [(a*(n+1)+b, (a+1)*(n+1)+b, (a+1)*(n+1)+b+1, a*(n+1)+b+1) for a in range(n) for b in range(n)], k.cloth(c)); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .008
                o.data.transform(Matrix.Translation(-ln[i])); o.location = ln[i]; ph = i*.8; k.on_frame(lambda t, o=o, ph=ph: setattr(o, 'rotation_euler', (.13*math.sin(1.7*t + ph) + .06*math.sin(3.1*t + ph*2), 0, 0)))
    _houses([(-15, 15, 7, 2), (-6.5, 17, 6, 1), (2.5, 16, 7, 2), (11.5, 18, 7, 3), (21, 16, 7, 2), (-24, 20, 8, 3), (-12, 29, 7, 2), (0, 31, 8, 3), (12, 32, 7, 2), (25, 31, 8, 3), (-27, 36, 8, 2)], seed, light == 'night', -H)
    for i in range(7): k.palm((r.choice((-1, 1))*r.uniform(4, 26), r.uniform(10.5, 13) if i < 4 else r.uniform(23, 26), -H), r.uniform(6.5, 9.5), seed + i)
    k.power_line([(-30, 11.6), (-14, 11.6), (1.4, 11.6), (17, 11.6), (32, 11.6)], 7.6); r2 = random.Random(seed + 9); V = []; N = 90                        # hills
    for row in range(2):
        m = k.mat(('#10131f', '#0b0e18')[row] if light == 'night' else ('#6c6a78', '#57586a')[row], 1, 0, 0, 1, 0); hts = [6 + 5*math.sin(i*.19 + row*2) + 3*math.sin(i*.43 + row) + r2.uniform(-.5, .5) for i in range(N)]; y = 150 - row*25; V = [((i - N/2)*5, y, z) for i, hh in enumerate(hts) for z in (-H, -H + hh*(1 - .25*row))]; k._obj('hills', V, [(2*i, 2*i+2, 2*i+3, 2*i+1) for i in range(N-1)], m, False)
    if light == 'night': k.lamp((-3.4, -3.2, 3.2), (0, 1.5, .9), 330, 1.4, '#ffcb8c'); k.lamp((5, -4, 5), (0, 2, .8), 260, 3, '#7f9fff'); [k.lamp((a, 12.4, 1.2), (a, 16, .2), 160, 1, '#ffb860') for a in (-13, 1, 12)]
    return fl
