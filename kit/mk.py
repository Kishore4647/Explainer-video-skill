"""mk - small Blender modelling / animation kit for mechanism explainer videos.

Runs INSIDE Blender (4.2 or newer). Units: metres. Z is up, "front" faces -Y.
All times are SECONDS RELATIVE TO THE START OF THE SHOT.
The kit gives building blocks only. The hero object, set and staging of every
video are written fresh in the project's scene.py.
"""
import bpy, bmesh, math, random, os
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

FPS = 30
_callbacks = []      # fn(t) run on every rendered frame
_anchors = {}        # name -> (object, Vector offset)
_mats = {}
FONT = None          # set by driver

# ------------------------------------------------------------------ core
def fr(t):
    return 1 + t * FPS

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _callbacks.clear(); _anchors.clear(); _mats.clear()
    random.seed(7); np.random.seed(7)

def _link(o):
    bpy.context.scene.collection.objects.link(o)
    return o

def on_frame(fn):
    """Register fn(t) for procedural motion (flow, vibration, counters)."""
    _callbacks.append(fn); return fn

def anchor(name, obj=None, offset=(0, 0, 0)):
    """Name a 3D point. Overlays of type callout/cross/tick can follow it."""
    if obj is None:
        obj = empty(name, offset); offset = (0, 0, 0)
    _anchors[name] = (obj, Vector(offset))

def hexc(h):
    """'#rrggbb' or an (r,g,b) sRGB tuple -> linear rgba."""
    if isinstance(h, str):
        h = h.lstrip('#'); h = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in h[:3]) + (1,)

# ------------------------------------------------------------- materials
def _newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes['Principled BSDF'] if 'Principled BSDF' in nt.nodes else \
        next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')

def _coord(nt, scale=1.0, axis=None):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    mp = nt.nodes.new('ShaderNodeMapping')
    s = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
    mp.inputs['Scale'].default_value = s
    out = tc.outputs['Object']
    if axis == 'XZ' or axis == 'YZ':       # vertical surfaces for 2D patterns
        sep = nt.nodes.new('ShaderNodeSeparateXYZ'); com = nt.nodes.new('ShaderNodeCombineXYZ')
        nt.links.new(out, sep.inputs[0])
        nt.links.new(sep.outputs['X' if axis == 'XZ' else 'Y'], com.inputs[0])
        nt.links.new(sep.outputs['Z'], com.inputs[1]); out = com.outputs[0]
    nt.links.new(out, mp.inputs['Vector'])
    return mp.outputs[0]

def _noise(nt, vec, scale, detail=4, rough=.6):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    nt.links.new(vec, n.inputs['Vector'])
    return n.outputs[0]

def _ramp(nt, fac, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); el = r.color_ramp.elements
    while len(el) < len(stops): el.new(.5)
    for e, (p, c) in zip(el, stops): e.position = p; e.color = c
    nt.links.new(fac, r.inputs[0]); return r.outputs[0]

def _bump(nt, bsdf, h, strength, dist=.01):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist
    nt.links.new(h, b.inputs['Height']); nt.links.new(b.outputs[0], bsdf.inputs['Normal'])

def _shade(c, k): return tuple(min(1, x * k) for x in c[:3]) + (1,)

def mat(color='#888888', rough=.5, metal=0., wear=.35, scale=3., bump=.15, clear=0., name=None):
    """General weathered surface. wear 0 = clean, 1 = very patchy."""
    key = ('mat', str(color), rough, metal, wear, scale, bump, clear)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat(name or 'mat'); c = hexc(color); v = _coord(nt)
    n = _noise(nt, v, scale, 6, .65)
    col = _ramp(nt, n, [(.3, _shade(c, 1 - .55 * wear)), (.52, c), (.75, _shade(c, 1 + .25 * wear))])
    nt.links.new(col, b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal
    r = _ramp(nt, n, [(.3, (min(1, rough + .2 * wear),) * 3 + (1,)), (.7, (rough,) * 3 + (1,))])
    nt.links.new(r, b.inputs['Roughness'])
    if clear and 'Coat Weight' in b.inputs: b.inputs['Coat Weight'].default_value = clear
    if bump: _bump(nt, b, _noise(nt, v, scale * 14, 3), bump, .004)
    _mats[key] = m; return m

def paint(color, wear=.25):   return mat(color, .32, 0, wear, 2.5, .05, .4)
def plastic(color):           return mat(color, .38, 0, .08, 2, 0)
def rubber(color='#17171a'):  return mat(color, .8, 0, .3, 6, .2)
def cloth(color):             return mat(color, .9, 0, .25, 7, .3)
def plaster(color='#e3cf9c'): return mat(color, .9, 0, .4, .7, .35)
def concrete(color='#a9a59b'):return mat(color, .9, 0, .5, 1.6, .5)
def soil(color='#a4602f'):    return mat(color, 1., 0, .7, 1.3, .9)
def asphalt():                return mat('#2b2c30', .85, 0, .5, 9, .9)
def skin(color='#8a5638'):    return mat(color, .55, 0, .12, 4, 0)

def metal(color='#b9bec6', rough=.3, brushed=True, axis='Z'):
    key = ('metal', color, rough, brushed, axis)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat('metal'); c = hexc(color)
    st = {'X': (1, 60, 60), 'Y': (60, 1, 60), 'Z': (60, 60, 1)}[axis] if brushed else (4, 4, 4)
    n = _noise(nt, _coord(nt, st), 1.0 if brushed else 2., 4)
    nt.links.new(_ramp(nt, n, [(.25, _shade(c, .72)), (.7, c)]), b.inputs['Base Color'])
    nt.links.new(_ramp(nt, n, [(.3, (rough + .15,) * 3 + (1,)), (.7, (rough,) * 3 + (1,))]), b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = .85
    _mats[key] = m; return m

def wood(color='#6b3a1e'):
    key = ('wood', color)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat('wood'); c = hexc(color)
    n = _noise(nt, _coord(nt, (2, 22, 22)), 1.4, 6, .7)
    nt.links.new(_ramp(nt, n, [(.3, _shade(c, .45)), (.55, c), (.8, _shade(c, 1.5))]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .5; _bump(nt, b, n, .2)
    _mats[key] = m; return m

def tiles(color='#efe6cf', grout='#9c9484', size=.3, axis='XY', brick=False, ratio=None, rough=None):
    """Tiled or brick surface. axis='XZ'/'YZ' for walls, 'XY' for floors."""
    key = ('tiles', color, grout, size, axis, brick, ratio)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat('tiles'); c = hexc(color)
    t = nt.nodes.new('ShaderNodeTexBrick'); t.offset = .5 if brick else 0
    nt.links.new(_coord(nt, 1, axis), t.inputs['Vector'])
    I = t.inputs; I['Scale'].default_value = 1
    I['Color1'].default_value = c; I['Color2'].default_value = _shade(c, .78 if brick else .93)
    I['Mortar'].default_value = hexc(grout); I['Mortar Size'].default_value = size * .03
    I['Brick Width'].default_value = size; I['Row Height'].default_value = size * (ratio or (.36 if brick else 1))
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough if rough is not None else (.9 if brick else .25)
    inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1
    nt.links.new(t.outputs['Fac'], inv.inputs[1]); _bump(nt, b, inv.outputs[0], .5, .005)
    _mats[key] = m; return m

def glow(color='#ff7a1a', strength=1.2):
    """Emissive highlight. animate with key_glow()."""
    m, nt, b = _newmat('glow'); c = hexc(color)
    b.inputs['Base Color'].default_value = c
    b.inputs['Emission Color'].default_value = c; b.inputs['Emission Strength'].default_value = strength
    return m

def key_glow(m, keys):
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    key(m.node_tree, f'nodes["{b.name}"].inputs[{list(b.inputs).index(b.inputs["Emission Strength"])}].default_value', keys)

def key_color(m, keys):
    """Animate base colour (clean colour, no wear) e.g. metal heating up."""
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); s = b.inputs['Base Color']
    for l in list(s.links): m.node_tree.links.remove(l)
    key(m.node_tree, f'nodes["{b.name}"].inputs[{list(b.inputs).index(s)}].default_value', [(t, hexc(c)) for t, c in keys])

def _blend(m):
    if hasattr(m, 'surface_render_method'): m.surface_render_method = 'BLENDED'
    if hasattr(m, 'use_transparency_overlap'): m.use_transparency_overlap = False

def glass(color='#bfe3ff', alpha=.25):
    key = ('glass', color, alpha)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat('glass'); b.inputs['Base Color'].default_value = hexc(color)
    b.inputs['Alpha'].default_value = alpha; b.inputs['Roughness'].default_value = .05
    _blend(m); _mats[key] = m; return m

def water(color='#3aa0dc', alpha=.72):
    m = glass(color, alpha); return m

CUT = '#d8261c'   # section faces are red in this style

def section_mat(color=CUT):
    return mat(color, .6, 0, .1, 3, 0)

# -------------------------------------------------------------- geometry
def _obj(name, verts, faces, m=None, smooth=True, angle=35, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.validate(); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = _link(bpy.data.objects.new(name, me)); o.location = loc
    if m: me.materials.append(m)
    if smooth and len(me.polygons):
        me.shade_smooth()
        if hasattr(me, 'set_sharp_from_angle'): me.set_sharp_from_angle(angle=math.radians(angle))
    return o

def _bevel(o, w, seg=2):
    if w:
        b = o.modifiers.new('bevel', 'BEVEL'); b.width = w; b.segments = seg
        b.limit_method = 'ANGLE'; b.angle_limit = math.radians(35); b.harden_normals = True
    return o

_AX = {'Z': Matrix.Identity(3), 'X': Matrix.Rotation(math.pi / 2, 3, 'Y'), 'Y': Matrix.Rotation(-math.pi / 2, 3, 'X')}

def empty(name='empty', loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); o.empty_display_size = .1; o.location = loc
    return _link(o)

_BF = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
def _boxv(c, s):
    x, y, z = c; a, b, d = (k / 2 for k in s)
    return [(x-a, y-b, z-d), (x+a, y-b, z-d), (x+a, y+b, z-d), (x-a, y+b, z-d),
            (x-a, y-b, z+d), (x+a, y-b, z+d), (x+a, y+b, z+d), (x-a, y+b, z+d)]

def box(size, loc=(0, 0, 0), m=None, bevel=.01, name='box'):
    o = _obj(name, _boxv((0, 0, 0), size), _BF, m, True, 35, loc)
    return _bevel(o, min(bevel, min(size) * .45))

def boxes(items, m=None, bevel=0, name='boxes', loc=(0, 0, 0)):
    """Many boxes as ONE object: items=[(centre, size), ...]. Use for detail."""
    v, f = [], []
    for c, s in items:
        n = len(v); v += _boxv(c, s); f += [tuple(i + n for i in q) for q in _BF]
    return _bevel(_obj(name, v, f, m, True, 35, loc), bevel, 1)

def lathe(profile, loc=(0, 0, 0), m=None, axis='Z', seg=64, bevel=0, name='lathe', closed=False):
    """Revolve [(radius, height), ...] around axis. closed=True joins last to first (thick shells)."""
    R = _AX[axis]; v, f = [], []; n = len(profile)
    for r, h in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg; v.append(R @ Vector((r * math.cos(a), r * math.sin(a), h)))
    for j in range(n if closed else n - 1):
        k = (j + 1) % n
        for i in range(seg):
            q = (i + 1) % seg; f.append((j*seg+i, j*seg+q, k*seg+q, k*seg+i))
    if not closed:
        for j in (0, n - 1):
            if profile[j][0] > 1e-5: f.append(tuple(j*seg+i for i in range(seg)))
    o = _obj(name, v, f, m, True, 35, loc)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return _bevel(o, bevel)

def cyl(r, h, loc=(0, 0, 0), m=None, axis='Z', bevel=.004, r2=None, seg=64, name='cyl'):
    """Solid cylinder (cone if r2) centred on loc."""
    return lathe([(r, -h/2), (r if r2 is None else r2, h/2)], loc, m, axis, seg, min(bevel, h * .3, r * .3), name)

def tube(ro, ri, h, loc=(0, 0, 0), m=None, axis='Z', bevel=.002, seg=64, name='tube'):
    return lathe([(ri, -h/2), (ro, -h/2), (ro, h/2), (ri, h/2)], loc, m, axis, seg, min(bevel, (ro-ri)*.3), name, True)

def ring(r, wire, loc=(0, 0, 0), m=None, axis='Z', name='ring'):
    p = [(r + wire*math.cos(a), wire*math.sin(a)) for a in (2*math.pi*i/14 for i in range(14))]
    return lathe(p, loc, m, axis, 64, 0, name, True)

def ball(r, loc=(0, 0, 0), m=None, scale=(1, 1, 1), name='ball'):
    p = [(max(0, r*math.sin(math.pi*i/20)), -r*math.cos(math.pi*i/20)) for i in range(21)]
    o = lathe(p, loc, m, 'Z', 32, 0, name); o.scale = scale; return o

def sweep(pts, r, m=None, seg=12, cyclic=False, loc=(0, 0, 0), name='sweep', smooth=True):
    """Round tube through 3D points: pipes, wires, springs, handles."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r
    cu.bevel_resolution = max(1, seg // 4); cu.use_fill_caps = True
    s = cu.splines.new('POLY' if not smooth else 'NURBS'); s.points.add(len(pts) - 1)
    for p, q in zip(s.points, pts): p.co = (*q, 1)
    if smooth: s.order_u = min(4, len(pts)); s.use_endpoint_u = not cyclic; s.resolution_u = 6
    s.use_cyclic_u = cyclic
    if m: cu.materials.append(m)
    o = _link(bpy.data.objects.new(name, cu)); o.location = loc; return o

def spring(r, wire, length, turns, loc=(0, 0, 0), m=None, axis='Z', name='spring'):
    """Coil starting at loc and running +axis. Compress by keying scale on that axis."""
    R = _AX[axis]; n = int(turns * 20)
    return sweep([R @ Vector((r*math.cos(i*.314159), r*math.sin(i*.314159), length*i/n)) for i in range(n + 1)],
                 wire, m, 10, False, loc, name)

def extrude(outline, depth, loc=(0, 0, 0), m=None, axis='Y', bevel=.003, name='extrude', holes=()):
    """Extrude a 2D outline [(x,z)...] (axis Y), [(x,y)...] (Z) or [(y,z)...] (X), centred on loc."""
    to = {'Y': lambda a, b, d: (a, d, b), 'Z': lambda a, b, d: (a, b, d), 'X': lambda a, b, d: (d, a, b)}[axis]
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = depth / 2
    for loop in [outline, *holes]:
        s = cu.splines.new('POLY'); s.points.add(len(loop) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, loop): p.co = (q[0], q[1], 0, 1)
    tmp = _link(bpy.data.objects.new('tmp', cu)); bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    v = [to(*x.co) for x in me.vertices]; f = [tuple(p.vertices) for p in me.polygons]
    bpy.data.objects.remove(tmp)
    o = _obj(name, v, f, m, True, 35, loc)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return _bevel(o, bevel, 1)

def gear(r, teeth, thick, loc=(0, 0, 0), m=None, axis='Y', bore=.2, name='gear'):
    d = 2.2 * r / teeth; pts = []
    for i in range(teeth):
        for off, rad in ((-.27, r - d*.6), (-.15, r + d*.5), (.15, r + d*.5), (.27, r - d*.6)):
            a = 2 * math.pi * (i + off) / teeth; pts.append((rad*math.cos(a), rad*math.sin(a)))
    hole = [(r*bore*math.cos(2*math.pi*i/24), r*bore*math.sin(2*math.pi*i/24)) for i in range(24)]
    return extrude(pts, thick, loc, m, axis, min(.003, thick*.1), name, [hole])

def bolts(points, r=.012, h=.01, m=None, axis='Z', name='bolts'):
    """Hex heads at many points as one object. Cheap way to add believable detail."""
    R = _AX[axis]; v, f = [], []
    for p in points:
        n = len(v)
        for z in (0, h):
            for i in range(6):
                a = math.pi*i/3; v.append(Vector(p) + R @ Vector((r*math.cos(a), r*math.sin(a), z)))
        f += [tuple(n+i for i in range(6)), tuple(n+6+i for i in range(6))]
        f += [(n+i, n+(i+1) % 6, n+6+(i+1) % 6, n+6+i) for i in range(6)]
    return _obj(name, v, f, m or metal(), False)

def circle_pts(r, n, axis='Z', centre=(0, 0, 0), start=0.):
    R = _AX[axis]
    return [Vector(centre) + R @ Vector((r*math.cos(start+2*math.pi*i/n), r*math.sin(start+2*math.pi*i/n), 0)) for i in range(n)]

def loft(sections, loc=(0, 0, 0), m=None, seg=20, sub=1, name='loft', power=2.):
    """Organic body from ellipses [(z, rx, ry, (dx,dy)?), ...]. power>2 = boxier."""
    v, f = [], []
    for s in sections:
        z, rx, ry = s[:3]; dx, dy = s[3] if len(s) > 3 else (0, 0)
        for i in range(seg):
            a = 2*math.pi*i/seg; c, d = math.cos(a), math.sin(a)
            v.append((dx + rx*math.copysign(abs(c)**(2/power), c), dy + ry*math.copysign(abs(d)**(2/power), d), z))
    for j in range(len(sections) - 1):
        f += [(j*seg+i, j*seg+(i+1) % seg, (j+1)*seg+(i+1) % seg, (j+1)*seg+i) for i in range(seg)]
    f += [tuple(range(seg)), tuple((len(sections)-1)*seg+i for i in range(seg))]
    o = _obj(name, v, f, m, True, 80, loc)
    if sub: s = o.modifiers.new('sub', 'SUBSURF'); s.levels = s.render_levels = sub
    return o

def text3d(s, size, loc=(0, 0, 0), m=None, rot=(90, 0, 0), depth=.004, align='CENTER', name='text3d'):
    """3D sign lettering, LATIN / DIGITS ONLY: Blender does not shape Indic scripts."""
    if any(0x0900 <= ord(c) <= 0x0DFF for c in s):
        raise ValueError('text3d cannot shape Indic scripts; use an overlay label instead: ' + s)
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth
    cu.align_x = align; cu.align_y = 'CENTER'
    if FONT and os.path.exists(FONT): cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    if m: cu.materials.append(m)
    o = _link(bpy.data.objects.new(name, cu)); o.location = loc
    o.rotation_euler = [math.radians(a) for a in rot]; return o

def merged(protos, transforms, m, name='merged', smooth=False):
    """Merge many instances: protos=[(verts Nx3, faces)], transforms=[(proto_i, Matrix4, shade 0..1)]."""
    v, f, c, n = [], [], [], 0
    P = [(np.asarray(a, float), b) for a, b in protos]
    for i, M, s in transforms:
        a, b = P[i]; M = np.array(M)
        v.append(a @ M[:3, :3].T + M[:3, 3]); f += [tuple(q + n for q in p) for p in b]
        c.append(np.full(len(a), s)); n += len(a)
    me = bpy.data.meshes.new(name); me.from_pydata(np.concatenate(v).tolist(), [], f); me.update()
    at = me.attributes.new('var', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.concatenate(c).astype('f'))
    me.materials.append(m)
    if smooth: me.shade_smooth()
    return _link(bpy.data.objects.new(name, me))

def var_mat(c1, c2, rough=.9, bump=0., name='var'):
    """Material whose colour runs c1..c2 per instance of merged()."""
    key = ('var', c1, c2, rough, bump)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat(name); a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'var'
    nt.links.new(_ramp(nt, a.outputs['Fac'], [(0, hexc(c1)), (1, hexc(c2))]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if bump: _bump(nt, b, _noise(nt, _coord(nt), 40, 3), bump, .004)
    _mats[key] = m; return m

# ---------------------------------------------------- hierarchy, cutaways
def group(name, objs, origin=(0, 0, 0)):
    """Parent objects to a new empty at origin, keeping their world position."""
    g = empty(name, origin); bpy.context.view_layer.update()
    for o in objs: parent(o, g)
    return g

def parent(o, p):
    bpy.context.view_layer.update()
    root = o
    root.parent = p; root.matrix_parent_inverse = p.matrix_world.inverted(); return o

def tree_of(o):
    return [o] + list(o.children_recursive)

def bake(o):
    """Apply modifiers / convert curves to a plain mesh in place."""
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    if o.type != 'MESH':
        n = _link(bpy.data.objects.new(o.name, me)); n.matrix_world = o.matrix_world.copy()
        n.parent = o.parent; n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        bpy.data.objects.remove(o); return n
    o.modifiers.clear(); o.data = me; return o

def cutaway(objs, size, loc, color=CUT):
    """Remove a box-shaped chunk so the inside shows; exposed section faces turn red.
    Returns the (new) objects. Do this BEFORE group()/animation."""
    out = []; sm = section_mat(color); loc = Vector(loc) + Vector((1.3e-4, 1.7e-4, 1.1e-4))   # never coplanar with mesh vertices
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        o = bake(o)
        c = _obj('cutter', _boxv((0, 0, 0), size), _BF, sm, False, 35, loc)
        b = o.modifiers.new('cut', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'
        if hasattr(b, 'material_mode'): b.material_mode = 'TRANSFER'
        o = bake(o); bpy.data.objects.remove(c)
        if not len(o.data.polygons): raise ValueError(f'cutaway removed all of {o.name}')
        bm = bmesh.new(); bm.from_mesh(o.data); leak = sum(not e.is_manifold for e in bm.edges); bm.free()
        if leak: print(f'WARN cutaway: {o.name} has {leak} open edges; is the source shape closed? shift the cut by a millimetre')
        out.append(o)
    return out

# ------------------------------------------------------------- animation
def _fcurves(idb):
    act = idb.animation_data.action
    if hasattr(act, 'fcurves'): return list(act.fcurves)
    return [fc for la in act.layers for st in la.strips for cb in st.channelbags for fc in cb.fcurves]

def key(o, path, keys, ease='smooth'):
    """key(obj,'location',[(0,(0,0,0)),(1.5,(0,0,1))]). ease: smooth linear back bounce expo const.
    path may be a data path, e.g. 'location', 'rotation_euler' (radians), 'scale', 'hide_render'."""
    for t, v in keys:
        if '[' in path:
            base, prop = path.rsplit('.', 1); setattr(o.path_resolve(base), prop, v)
        else: setattr(o, path, v)
        o.keyframe_insert(path, frame=fr(t))
    ip = {'smooth': 'BEZIER', 'linear': 'LINEAR', 'back': 'BACK', 'bounce': 'BOUNCE', 'expo': 'EXPO', 'const': 'CONSTANT'}[ease]
    for fc in _fcurves(o):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                k.interpolation = ip
                if ip == 'BEZIER': k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
                elif ip in ('BACK', 'BOUNCE', 'EXPO'): k.easing = 'EASE_OUT'
            fc.update()
    return o

def move(o, t0, t1, delta, ease='smooth'):
    p = Vector(o.location); return key(o, 'location', [(t0, p), (t1, p + Vector(delta))], ease)

def come_from(o, t0, t1, delta, ease='expo'):
    """Part flies in from an offset and lands in its modelled place."""
    p = Vector(o.location); return key(o, 'location', [(t0, p + Vector(delta)), (t1, p)], ease)

def turn(o, axis, keys, ease='smooth'):
    """turn(obj,'X',[(0,0),(2,90)]) degrees around one local axis."""
    i = 'XYZ'.index(axis); base = list(o.rotation_euler)
    def e(a): r = base[:]; r[i] += math.radians(a); return r
    return key(o, 'rotation_euler', [(t, e(a)) for t, a in keys], ease)

def spin(o, axis, rps, t0=0., t1=30.):
    return turn(o, axis, [(t0, 0), (t1, 360 * rps * (t1 - t0))], 'linear')

def pop(o, t, dur=.3):
    """Appear with an overshoot at time t."""
    s = Vector(o.scale); key(o, 'scale', [(t, s * .001), (t + dur, s)], 'back')
    show(o, t); return o

def show(o, t0=None, t1=None):
    for x in tree_of(o):
        ks = ([(0, True)] if t0 and t0 > 0 else []) + [(t0 or 0, False)] + ([(t1, True)] if t1 is not None else [])
        key(x, 'hide_render', ks, 'const')
    return o

def xray(objs, t0, t1, alpha=.13, back=None):
    """Fade solid parts to a see-through ghost between t0 and t1 (optionally back=(t2,t3))."""
    done = {}
    for root in (objs if isinstance(objs, (list, tuple)) else [objs]):
        for o in tree_of(root):
            if o.type not in ('MESH', 'CURVE', 'FONT'): continue
            for i, m in enumerate(o.data.materials):
                if m.name not in done:
                    c = m.copy(); _blend(c); done[m.name] = c
                    b = next(n for n in c.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                    k = [(t0, 1.), (t1, alpha)] + ([(back[0], alpha), (back[1], 1.)] if back else [])
                    key(c.node_tree, f'nodes["{b.name}"].inputs[{list(b.inputs).index(b.inputs["Alpha"])}].default_value', k)
                o.data.materials[i] = done[m.name]

def shake(o, amp, hz, t0=0., t1=99., axis=(1, 0, .4)):
    """Vibration / engine idle. o must not have keyed location (wrap it in group())."""
    p = Vector(o.location); a = Vector(axis)
    def f(t):
        k = amp * math.sin(2*math.pi*hz*t) * (.7 + .3*math.sin(17*t)) if t0 <= t <= t1 else 0
        o.location = p + a * k
    on_frame(f); return o

def _along(pts, u):
    P = [Vector(p) for p in pts]; L = [(b - a).length for a, b in zip(P, P[1:])]; d = u * sum(L)
    for a, b, l in zip(P, P[1:], L):
        if d <= l and l: return a.lerp(b, d / l)
        d -= l
    return P[-1]

def flow(pts, n=24, speed=.5, r=.012, m=None, t0=0., t1=99., jitter=.0, stretch=1.):
    """Moving dots along a path: water, air, current, oil. speed = path lengths per second."""
    m = m or glow('#59c2ff', 1.5); O = []; rnd = random.Random(len(pts) * 31 + n)
    proto = ball(r, m=m, name='flow')
    for i in range(n):
        o = proto if i == 0 else _link(bpy.data.objects.new('flow', proto.data))
        o.scale = (1, 1, stretch); O.append((o, i / n, Vector([rnd.uniform(-jitter, jitter) for _ in range(3)])))
    def f(t):
        for o, ph, j in O:
            x = (t - t0) * speed + ph - 1; on = t0 <= t <= t1 and x >= 0 if t0 > 0 else t <= t1
            o.hide_render = not on
            if on: o.location = _along(pts, x % 1) + j
    on_frame(f); return [o for o, _, _ in O]

def _puffmat(color, density):
    m, nt, b = _newmat('puff'); _blend(m)
    if hasattr(m, 'use_transparency_overlap'): m.use_transparency_overlap = True   # no depth pre-pass: it breaks depth of field
    b.inputs['Base Color'].default_value = hexc(color); b.inputs['Roughness'].default_value = 1
    b.inputs['Emission Color'].default_value = hexc(color); b.inputs['Emission Strength'].default_value = .35
    tc = nt.nodes.new('ShaderNodeTexCoord'); ln = nt.nodes.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'
    nt.links.new(tc.outputs['Object'], ln.inputs[0])
    fall = _ramp(nt, ln.outputs['Value'], [(0, (1,)*4), (.95, (0, 0, 0, 1))])
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    av = nt.nodes.new('ShaderNodeVectorMath'); av.operation = 'ADD'
    nt.links.new(tc.outputs['Object'], av.inputs[0]); nt.links.new(oi.outputs['Random'], av.inputs[1])
    n = _ramp(nt, _noise(nt, av.outputs[0], 2.2, 5), [(.32, (0, 0, 0, 1)), (.68, (1,)*4)])
    x = None
    for s in (fall, n, oi.outputs['Alpha']):
        if x is None: x = s; continue
        mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nt.links.new(x, mu.inputs[0]); nt.links.new(s, mu.inputs[1]); x = mu.outputs[0]
    mu = nt.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = density
    nt.links.new(x, mu.inputs[0]); nt.links.new(mu.outputs[0], b.inputs['Alpha']); return m

def puffs(origin, direction=(0, 0, 1), t0=0., t1=99., n=26, life=1.2, size=(.02, .16), length=.7, spread=.25,
          color='#ffffff', density=.8):
    """Steam, smoke, dust, exhaust: soft camera-facing sprites."""
    m = _puffmat(color, density); rnd = random.Random(n); D = Vector(direction).normalized(); O = []
    me = bpy.data.meshes.new('puff'); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m)
    for i in range(n):
        o = _link(bpy.data.objects.new('puff', me)); o.visible_shadow = False
        O.append((o, i / n, Vector([rnd.gauss(0, spread) for _ in range(3)]), rnd.uniform(-3, 3)))
    src = origin
    def f(t):
        cam = bpy.context.scene.camera; q = cam.matrix_world.to_quaternion() if cam else Quaternion()
        base = src.matrix_world.translation if hasattr(src, 'matrix_world') else Vector(src)
        for o, ph, j, w in O:
            c = (t - t0) / life - ph; u = c % 1; born = t - u * life
            on = c >= 0 and t0 <= born <= t1; o.hide_render = not on
            if not on: continue
            o.location = base + (D + j * u) * length * (1 - (1 - u) ** 1.7)
            o.scale = (size[0] + (size[1] - size[0]) * u,) * 3
            o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q @ Quaternion((0, 0, 1), w * (.4 + u))
            o.color = (1, 1, 1, min(1, u * 8) * (1 - u) ** 1.3)
    on_frame(f)

def arrow3d(pts, r=.02, color='#ffd60a', head=2.6, name='arrow'):
    """Solid arrow along a path (force / direction). Group is returned; use pop()."""
    m = glow(color, .25); P = [Vector(p) for p in pts]; d = (P[-1] - P[-2]).normalized()
    s = sweep(P, r, m); c = lathe([(r*head, 0), (0, r*head*1.9)], P[-1], m, 'Z', 24)
    c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d)
    return group(name, [s, c], P[0])

# --------------------------------------------------------------- camera
_cam = {}
def camera(keys, fstop=None, ease='smooth'):
    """camera([(t, position, look_at, lens_mm), ...]). One key = locked shot with a slow push.
    fstop (e.g. 1.2..4 for macro) turns on depth of field focused on look_at."""
    cd = bpy.data.cameras.new('cam'); c = _link(bpy.data.objects.new('cam', cd)); tg = empty('look')
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36; cd.clip_start = max(.005, min(.2, .01 * min((Vector(q[1]) - Vector(q[2])).length for q in keys)));   # too near a limit makes far surfaces flicker
    cd.clip_end = 500
    tr = c.constraints.new('TRACK_TO'); tr.target = tg; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    if len(keys) == 1:
        t, p, l, f = keys[0]; p, l = Vector(p), Vector(l)
        keys = [(0, p, l, f), (_cam.get('dur', 3), p.lerp(l, .07), l, f)]; ease = 'linear'
    key(c, 'location', [(k[0], k[1]) for k in keys], ease); key(tg, 'location', [(k[0], k[2]) for k in keys], ease)
    key(cd, 'lens', [(k[0], k[3]) for k in keys], ease)
    if fstop: cd.dof.use_dof = True; cd.dof.focus_object = tg; cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = c; _cam['data'] = cd; return c

def whip(where='in', dur=.2, direction=1):
    """Fast blurred pan joining two shots: whip('out') on one, whip('in') on the next, same direction."""
    cd = _cam['data']; D = _cam['dur']; a = 1.6 * direction
    if where == 'in': key(cd, 'shift_x', [(0, -a), (dur, 0)], 'expo')
    else:
        key(cd, 'shift_x', [(D - dur, 0), (D, a)], 'smooth')

# ------------------------------------------------------------ sets / light
SKIES = {  # zenith, horizon, cloud, world strength, sun colour, sun energy, sun elevation
    'day':      ('#1f5fc4', '#a9d2f2', '#ffffff', 1., '#fff1d6', 4.2, 48),
    'morning':  ('#4d86c9', '#f3dcb6', '#fff3df', .9, '#ffd9a0', 3.8, 24),
    'golden':   ('#46659e', '#f0a766', '#ffd2a1', 1., '#ffb066', 4.2, 14),
    'overcast': ('#9fb0c0', '#dfe5ea', '#ffffff', 1., '#ffffff', 1.6, 60),
    'dusk':     ('#1a2450', '#c2697a', '#e59a8d', 1.1, '#ff9a80', 1.6, 12),
    'night':    ('#0b1533', '#2b3f78', '#33457a', 1.5, '#9db8ff', 1.4, 40),
    'studio':   ('#d9dde2', '#f2f2ee', '#f2f2ee', .7, '#ffffff', 2.4, 55),
}
def sky(kind='day', sun_from=-35, clouds=.5, strength=1., **override):
    """World + sun. sun_from = azimuth in degrees (0 = from the camera side -Y, +90 = from +X)."""
    z, h, c, ws, sc, se, el = SKIES[kind]
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    grad = _ramp(nt, sep.outputs['Z'], [(0, hexc(h)), (.09, hexc(h)), (.55, hexc(z))])
    if clouds:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 3.2); nt.links.new(tc.outputs['Generated'], mp.inputs[0])
        k = .62 - .22 * clouds; cl = _ramp(nt, _noise(nt, mp.outputs[0], 2.6, 7, .58), [(k, (0, 0, 0, 1)), (k + .2, (1,)*4)])
        mx = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(cl, mx.inputs[0]); nt.links.new(grad, mx.inputs[1]); mx.inputs[2].default_value = hexc(c); grad = mx.outputs[0]
    nt.links.new(grad, bg.inputs[0]); bg.inputs[1].default_value = ws * strength
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = override.get('energy', se) * strength; l.color = hexc(sc)[:3]; l.angle = math.radians(1.2)
    o = _link(bpy.data.objects.new('sun', l)); o.rotation_euler = (math.radians(90 - override.get('elevation', el)), 0, math.radians(sun_from)); return o

def lamp(loc, look=(0, 0, 0), energy=60, size=.6, color='#ffffff'):
    """Soft area light: rim, key or fill for interiors and macro shots."""
    l = bpy.data.lights.new('lamp', 'AREA'); l.energy = energy; l.size = size; l.color = hexc(color)[:3]
    o = _link(bpy.data.objects.new('lamp', l)); o.location = loc
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y'); return o

def ground(m=None, size=80, z=0., casts=False):
    """Flat ground. It receives shadows but casts none: a huge plane that shadows itself turns black for single frames in EEVEE.
    casts=True only when it must keep the sun out of a space below it."""
    o = _obj('ground', [(-size, -size, 0), (size, -size, 0), (size, size, 0), (-size, size, 0)], [(0, 1, 2, 3)], m or soil(), False, loc=(0, 0, z)); o.visible_shadow = casts; return o

def _hullrock(rnd):
    bm = bmesh.new()
    for _ in range(13):
        v = Vector([rnd.gauss(0, 1) for _ in range(3)]).normalized(); bm.verts.new((v.x, v.y * .85, v.z * .7))
    r = bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.delete(bm, geom=[g for g in r['geom_unused'] if isinstance(g, bmesh.types.BMVert)], context='VERTS')
    bm.verts.index_update(); out = ([tuple(v.co) for v in bm.verts], [tuple(v.index for v in f.verts) for f in bm.faces]); bm.free(); return out

def rocks(points, size=.03, c1='#4f5257', c2='#c9c8c2', vary=.45, seed=1, name='rocks'):
    """Angular stones at the given centres, merged in one mesh (thousands are fine)."""
    rnd = random.Random(seed); P = [_hullrock(rnd) for _ in range(12)]; T = []
    for p in points:
        s = size * rnd.uniform(1 - vary, 1 + vary); q = Euler([rnd.uniform(0, 6.28) for _ in range(3)]).to_matrix().to_4x4()
        T.append((rnd.randrange(12), Matrix.Translation(Vector(p)) @ q @ Matrix.Scale(s, 4), rnd.random()))
    return merged(P, T, var_mat(c1, c2, .85, .25), name)

def scatter(n, x, y, z=0., seed=1, avoid=None):
    """n random points in ranges x=(a,b), y=(a,b). avoid(px,py)->True skips a point."""
    r = random.Random(seed); out = []
    for _ in range(n):
        p = (r.uniform(*x), r.uniform(*y), z)
        if not (avoid and avoid(p[0], p[1])): out.append(p)
    return out

def grass(points, h=.18, c1='#3f6b1f', c2='#93a83c', blades=7, seed=2):
    r = random.Random(seed); P = [([(-.05, 0, 0), (.05, 0, 0), (.0, .25, 1)], [(0, 1, 2)])]; T = []
    for p in points:
        for _ in range(blades):
            M = Matrix.Translation(Vector(p) + Vector((r.gauss(0, .05), r.gauss(0, .05), 0))) @ Euler((r.gauss(0, .3), r.gauss(0, .3), r.uniform(0, 6.3))).to_matrix().to_4x4()
            T.append((0, M @ Matrix.Scale(h * r.uniform(.5, 1.2), 4), r.random()))
    return merged(P, T, var_mat(c1, c2), 'grass')

def tree(loc, h=5., spread=1.9, c1='#1d4d16', c2='#7fc244', leaves=15000, seed=3, trunk='#4a3324'):
    """Broad-leaf tree (neem / rain-tree feel)."""
    r = random.Random(seed); m = mat(trunk, .95, 0, .5, 5, .6); L = Vector(loc); out = []; T = []
    top = L + Vector((0, 0, h * .42)); out.append(sweep([L, L + Vector((.05*h*.3, 0, h*.2)), top], h * .032, m))
    blobs = []
    for i in range(8):
        a = i * 2.4 + r.random(); d = spread * r.uniform(.25, .8); c = L + Vector((d*math.cos(a), d*math.sin(a)*.8, h * r.uniform(.58, .88)))
        blobs.append((c, spread * r.uniform(.42, .62))); out.append(sweep([top - Vector((0, 0, h*.1)), top.lerp(c, .5) - Vector((0, 0, .1)), c], h * .013, m))
    quad = ([(-.5, -.35, 0), (.5, -.35, .1), (.5, .35, 0), (-.5, .35, .1)], [(0, 1, 2, 3)])
    for i in range(leaves):
        c, R = blobs[i % len(blobs)]; v = Vector([r.gauss(0, 1) for _ in range(3)]).normalized(); v.z *= .7
        p = c + v * R * r.uniform(.72, 1.05)
        M = Matrix.Translation(p) @ Euler([r.uniform(0, 6.3) for _ in range(3)]).to_matrix().to_4x4() @ Matrix.Scale(h * .02 * r.uniform(.7, 1.4), 4)
        T.append((0, M, max(0, min(1, .5 + .4 * v.z + r.gauss(0, .2)))))
    out.append(merged([quad], T, var_mat(c1, c2, .75), 'leaves')); return out

def palm(loc, h=6., seed=4):
    r = random.Random(seed); L = Vector(loc); top = L + Vector((h*.06, 0, h)); out = [sweep([L, L + Vector((-.02*h, 0, h*.5)), top], h*.022, mat('#8f7350', .95, 0, .5, 8, .6))]
    tri = ([(-.5, 0, 0), (.5, 0, 0), (0, 1, 0)], [(0, 1, 2)]); T = []
    for i in range(13):
        a = i * 6.283 / 13 + r.random() * .3; R = h * .34 * r.uniform(.85, 1.1); lift = r.uniform(.1, .7)
        for j in range(26):
            u = j / 25; c = top + Vector((math.cos(a)*R*u, math.sin(a)*R*u, R*(lift*u - 1.05*u*u)))
            for s in (-1, 1):
                M = Matrix.Translation(c) @ Euler((-.75, 0, a - math.pi/2 + s*1.05)).to_matrix().to_4x4()
                T.append((0, M @ Matrix.Diagonal((h*.02, h*.13*(1-.7*u), 1, 1)), r.random()))
    out.append(merged([tri], T, var_mat('#2c5a1c', '#86b13d', .7), 'fronds')); return out

def building(loc, w=6., d=4., floors=3, color='#e9b9a4', trim='#f4ead8', fh=2.9, cols=None, seed=5):
    """Simple background block with framed windows and a parapet. Front faces -Y."""
    x, y, z = loc; H = floors * fh; cols = cols or max(2, int(w / 1.7)); fy = y - d/2
    b = [box((w, d, H), (x, y, z + H/2), plaster(color), .02)]; tr, gl, sills = [], [], []
    for f in range(floors):
        for c in range(cols):
            cx = x - w/2 + w*(c + .5)/cols; cz = z + f*fh + fh*.55
            gl.append(((cx, fy - .01, cz), (.8, .06, 1.15))); tr += [((cx + s*.43, fy - .04, cz), (.08, .1, 1.3)) for s in (-1, 1)]
            tr += [((cx, fy - .04, cz), (.04, .1, 1.15)), ((cx, fy - .04, cz + .1), (.8, .1, .04))]; sills.append(((cx, fy - .16, cz + .72), (1.1, .4, .07)))
    b += [boxes(gl, mat('#27303a', .15, 0, .1, 3, 0)), boxes(tr + sills, plaster(trim)), box((w + .25, d + .25, .35), (x, y, z + H + .1), plaster(trim), .02)]
    return b

def compound_wall(x0, x1, y, h=1.7, color='#e5c88c', base='#9c4a2c', every=2.6, brick=False, z=0.):
    n = max(1, int((x1 - x0) / every)); m = tiles('#a8452c', '#c9b8a2', .26, 'XZ', True) if brick else plaster(color); L = x1 - x0; cx = (x0 + x1) / 2
    return [box((L, .16, h), (cx, y, z + h/2), m, .005), box((L, .2, .28), (cx, y, z + .14), plaster(base), .005), box((L, .26, .08), (cx, y, z + h + .03), plaster('#efe6d2'), .01),
            boxes([((x0 + i*L/n, y, z + h/2 + .08), (.32, .32, h + .16)) for i in range(n + 1)], plaster('#efe6d2'), .01)]

def power_line(points, h=7.5, sag=.35):
    """Concrete poles with three sagging wires through the given (x,y) points."""
    c = concrete('#b5b0a5'); k = mat('#1b1b1d', .6); out = []
    for x, y in points: out += [box((.24, .24, h), (x, y, h/2), c, .02), box((1.7, .1, .1), (x, y, h - .5), k, .01), cyl(.24, .6, (x + .35, y, h - 1.9), k)]
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        for o in (-.75, 0, .75):
            A, B = Vector((ax + o, ay, h - .4)), Vector((bx + o, by, h - .4))
            out.append(sweep([A.lerp(B, i/8) - Vector((0, 0, sag*4*(i/8)*(1 - i/8))) for i in range(9)], .014, k, 4))
    return out

def room(w=4., d=3., h=2.8, wall=None, floor=None, side=True):
    """Back wall at y=+d/2, floor at z=0, optional left wall. Camera looks from -Y."""
    out = [box((w, .1, h), (0, d/2 + .05, h/2), wall or plaster(), 0), box((w, d + 3, .1), (0, -1.5, -.05), floor or tiles('#c9bfae', size=.6), 0)]
    if side: out.append(box((.1, d + 3, h), (-w/2, -1.5, h/2), wall or plaster(), 0))
    return out

# ---------------------------------------------------------------- people
def _sculpt(parts, voxel, smooth=4, name='body', m=None):
    """Fuse overlapping closed shapes into one continuous surface."""
    V, F = [], []
    for o in parts:
        o = bake(o); n = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]; F += [tuple(i + n for i in p.vertices) for p in o.data.polygons]; bpy.data.objects.remove(o)
    o = _obj(name, V, F, None, False); r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel
    if smooth: s = o.modifiers.new('s', 'SMOOTH'); s.iterations = smooth; s.factor = .5
    o = bake(o); o.data.materials.clear()
    if m: o.data.materials.append(m)
    o.data.shade_smooth(); return o

def _patch(src, depth, offset, m, name='patch', wobble=0.):
    """Copy the area of src where depth(x,y,z) > 0, lifted by up to `offset`, blending to the skin at its edge.
    This is how hair, brows, moustache, towel, belt and sash follow the body exactly."""
    me = src.data; d = [depth(*v.co) for v in me.vertices]; keep = [p for p in me.polygons if max(d[i] for i in p.vertices) > 0]; idx, V, F = {}, [], []
    nb = {}
    for p in keep:
        q = list(p.vertices)
        for i, j in zip(q, q[1:] + q[:1]):
            for u, w in ((i, j), (j, i)):
                if d[u] <= 0 < d[w]: nb.setdefault(u, set()).add(w)
    for p in keep:
        if any(d[i] <= 0 and i not in nb for i in p.vertices) and len(p.vertices) == 4:      # corner cells: drop the far corner
            p_v = [i for i in p.vertices if d[i] > 0 or i in nb]
        else: p_v = list(p.vertices)
        if len(p_v) < 3: continue
        for i in p_v:
            if i not in idx:
                idx[i] = len(V); v = me.vertices[i]; k = max(0, min(1, d[i])); w = 1 + wobble * math.sin(v.co.x*330 + v.co.z*60) * math.sin(v.co.y*210)
                c = v.co
                if d[i] <= 0 and i in nb: c = sum((v.co.lerp(me.vertices[u].co, -d[i] / (d[u] - d[i])) for u in nb[i]), Vector()) / len(nb[i])
                V.append(c + v.normal * (offset * w * k**.5 - (.0012 if d[i] <= 0 else 0)))
        F.append(tuple(idx[i] for i in p_v))
    if not F: raise ValueError(f'{name}: empty patch')
    o = _obj(name, V, F, m, False); o.data.shade_smooth(); return o

def _ell(c, r): return ball(1., c, None, r)
def _lerp(x, pts):
    for (a, u), (b, v) in zip(pts, pts[1:]):
        if x <= b: return u + (v - u) * max(0, min(1, (x - a) / (b - a)))
    return pts[-1][1]

class Person:
    """Articulated stylised human, 1.7 m, feet at loc, facing -Y (face: degrees about Z).
    style: lungi | pants | shorts | skirt | saree.  hair_style: short | bun | long | bald.  build .85 slim .. 1.25 heavy.
    hands: relaxed | grip | point | flat.  towel / cap / belt: a colour or None.  check: second colour for a chequered shirt.
    joints: hips spine neck shL shR elL elR wrL wrR hipL hipR knL knR. L is the person's left (+X).
    pose(t, shL=(x,y,z), ...) degrees; negative X swings a limb forward, positive X bends the spine or head forward.
    reach(t,'R',(x,y,z)) puts the palm on a WORLD point (keyed). look(t, point) turns the head."""
    A, B = .29, .26
    _P = {'root': (0, 0, 0), 'hips': (0, 0, .9), 'spine': (0, 0, .96), 'neck': (0, .012, 1.376), 'shL': (.185, 0, 1.375), 'elL': (.185, 0, 1.085), 'wrL': (.185, 0, .825),
          'shR': (-.185, 0, 1.375), 'elR': (-.185, 0, 1.085), 'wrR': (-.185, 0, .825), 'hipL': (.088, 0, .9), 'knL': (.088, 0, .47), 'hipR': (-.088, 0, .9), 'knR': (-.088, 0, .47)}
    _UP = {'hips': 'root', 'spine': 'hips', 'neck': 'spine', 'shL': 'spine', 'elL': 'shL', 'wrL': 'elL', 'shR': 'spine', 'elR': 'shR', 'wrR': 'elR', 'hipL': 'hips', 'knL': 'hipL', 'hipR': 'hips', 'knR': 'hipR'}
    _END = {'hips': (0, 0, .97), 'spine': (0, 0, 1.36), 'neck': (0, 0, 1.75), 'wrL': (.185, -.01, .7), 'wrR': (-.185, -.01, .7), 'knL': (.088, 0, .03), 'knR': (-.088, 0, .03)}

    def __init__(s, loc=(0, 0, 0), face=0, shirt='#2f5fa8', lower='#ece6d8', style='lungi', skin_c='#96603f', hair='#15110f', moustache=True, cap=None, scale=1.,
                 hair_style='short', build=1., hands='relaxed', towel=None, belt=None, check=None, sleeves=.17, features=True):
        sk = _skin(skin_c); sh = _cloth(shirt, check); lo = _cloth(lower); ha = _hairmat(hair); bu = build; s.j = {}; s.meshes = []; s.cut = 1.375 - sleeves - .03
        for n, p in s._P.items():
            e = empty(n, Vector(p) - Vector(s._P[s._UP[n]]) if n in s._UP else p); e.rotation_mode = 'QUATERNION'; s.j[n] = e
            if n in s._UP: e.parent = s.j[s._UP[n]]
        s.root = s.j['root']; s._rig(); fem = style == 'saree' or hair_style in ('bun', 'long'); s.fem = fem; ws = .9 if fem else 1.
        # shirt: trunk, shoulders and sleeves are one surface
        T = [loft([(.88, .126*bu, .086*bu), (.96, .131*bu*ws, .09*bu), (1.05, .136*bu*ws, .098*bu*ws, (0, -.006*bu)), (1.18, .15*bu*(1+ws)/2, .108*bu, (0, -.004)), (1.29, .163*bu, .106*bu), (1.345, .165, .088), (1.382, .115, .072), (1.405, .072, .06), (1.43, .055, .054)], power=2.3)]
        if fem: T += [_ell((x*.064, -.072, 1.2), (.06, .05, .056)) for x in (-1, 1)]
        for x in (-1, 1): T += [_ell((x*.152, 0, 1.33), (.052, .052, .044)), loft([(1.375 - sleeves - .015, .05, .053), (1.375 - sleeves*.6, .046, .05), (1.31, .043, .048), (1.355, .026, .032)], (x*.186, 0, 0))]
        trunk = _sculpt(T, .0105, 9, 'shirt', sh); s._bind(trunk, ['hips', 'spine', 'shL', 'elL', 'shR', 'elR'])
        if not fem: s._add(_patch(trunk, lambda x, y, z: (z - 1.392 - .25*max(0, -y - .03))*60 if abs(x) < .1 else -1, .008, sh, 'collar'), ['spine'])
        if not check and not fem: s._add(_patch(trunk, lambda x, y, z: min((.013 - abs(x))*300, (z - .9)*50, (1.4 - z)*50) if y < 0 else -1, .003, _cloth(shirt, k=.8), 'placket'), ['hips', 'spine'])
        if towel: tw = lambda x, y, z: min((x - .045)*90, (.118 - x)*90, (z - (1.05 if y < 0 else 1.12))*60); s._add(_patch(trunk, tw, .014, _cloth(towel), 'towel', .25), ['spine'])
        # arms with hands
        for n, x in (('L', 1), ('R', -1)):
            P = [loft([(.815, .023, .029), (.86, .026, .03), (.95, .034, .035), (1.04, .037, .037), (1.09, .034, .036), (1.17, .039, .041), (1.26, .042, .045), (1.33, .036, .04)], (x*.185, 0, 0))] + s._hand(x, hands)
            s._add(_sculpt(P, .0052, 3, 'arm' + n, sk), ['sh'+n, 'el'+n, 'wr'+n])
        # legs and lower clothing
        long_ = style in ('lungi', 'skirt', 'saree')
        for n, x in (('L', 1), ('R', -1)):
            leg = [] if style == 'pants' else [loft([(.06, .034, .038, (0, .012)), (.12, .032, .037, (0, .01)), (.22, .043, .049, (0, .016)), (.33, .05, .058, (0, .016)), (.42, .046, .049, (0, .004)), (.48, .051, .054), (.6, .06, .065), (.76, .072, .08), (.88, .076, .086)], (x*.088, 0, 0))]
            foot = [loft([(.012, .044, .115, (0, -.05)), (.03, .044, .112, (0, -.047)), (.052, .037, .075, (0, -.02)), (.085, .034, .044, (0, .006))], (x*.088, 0, 0), power=2.3), _ell((x*.074, -.15, .025), (.017, .022, .015)), _ell((x*.095, -.148, .022), (.026, .018, .013))]
            if style == 'pants':
                s._add(_sculpt(foot, .007, 3, 'shoe' + n, mat('#2a2320', .5, 0, .4, 9, .2)), ['kn'+n])
            else: s._add(_sculpt(leg + foot, .008, 4, 'leg' + n, sk), ['hip'+n, 'kn'+n])
        if long_: s._skirt(lo, style, bu, _cloth(shirt if style == 'saree' else '#8e1f1f'))
        else:
            z0 = .075 if style == 'pants' else .5; P = [loft([(.8, .135*bu, .1*bu), (.88, .15*bu, .108*bu), (.95, .146*bu, .104*bu), (.985, .143*bu, .101*bu)], power=2.3)]
            for x in (-1, 1): P.append(loft([(z0, .062, .066), (z0 + .05, .061, .067), (.44 if z0 < .4 else .56, .064, .07), (.62, .073, .08), (.78, .083*bu, .093*bu), (.88, .078*bu, .098*bu)], (x*.09, 0, 0)))
            pn = _sculpt(P, .011, 4, 'trousers', lo); s._bind(pn, ['hips', 'hipL', 'knL', 'hipR', 'knR'])
            s._add(_patch(pn, lambda x, y, z: min((z - .945)*80, (1. - z)*80), .006, mat(belt or '#2b1d14', .5, 0, .3, 9, .1), 'belt'), ['hips'])
        if style == 'saree':
            f = lambda x, y, z: min((.125 - abs((z - 1.17) - x*1.25))*40, (z - .93)*60, (.15 - x)*60)
            s._add(_patch(trunk, f, .013, lo, 'pallu', .2), ['hips', 'spine', 'shL'])
        n0 = len(s.meshes); s._head(sk, ha, moustache, hair_style, cap, features, bu); z0 = s._P['neck'][2]
        for o in s.meshes[n0:]:                                               # head 10% larger, neck unchanged at its base
            for v in o.data.vertices: k = 1 + .1*max(0, min(1, (v.co.z - z0)/.08)); v.co = Vector((v.co.x*k, v.co.y*k, z0 + (v.co.z - z0)*k))
        s.root.location = loc; s.root.rotation_quaternion = Euler((0, 0, math.radians(face))).to_quaternion(); s.root.scale = (scale,)*3
        s.pose(0, shL=(3, -7, 0), shR=(3, 7, 0), elL=(-14, 0, 0), elR=(-14, 0, 0))

    # -- construction
    def _rig(s):
        a = bpy.data.armatures.new('rig'); s.arm = _link(bpy.data.objects.new('rig', a)); s.arm.parent = s.root; s.arm.hide_render = True
        vl = bpy.context.view_layer; vl.objects.active = s.arm; vl.update(); bpy.ops.object.mode_set(mode='EDIT')
        for n, p in s._P.items(): b = a.edit_bones.new(n); b.head = p; b.tail = Vector(p) + Vector((0, .05, 0)); b.roll = 0
        bpy.ops.object.mode_set(mode='OBJECT')
        for n in s._P: c = s.arm.pose.bones[n].constraints.new('COPY_TRANSFORMS'); c.target = s.j[n]
    def _seg(s, n):
        kids = [k for k, v in s._UP.items() if v == n]; return Vector(s._P[n]), Vector(s._END.get(n) or s._P[kids[0]])
    def _bind(s, o, bones, sharp=5):
        """Smooth skinning by distance to the bones; o is modelled in the rest pose."""
        V = np.array([v.co for v in o.data.vertices]); W = []; trunk_ = 'spine' in bones and 'shL' in bones; cut_ = s.cut
        for n in bones:
            a, b = (np.array(p) for p in s._seg(n)); d = b - a; u = np.clip(((V - a) @ d) / (d @ d), 0, 1)[:, None]; w = 1 / (np.linalg.norm(V - a - u*d, axis=1) + .004)**sharp
            if trunk_ and n[:2] in ('sh', 'el'):                              # only the sleeve follows the arm, never the side of the shirt
                e = 1 if n[-1] == 'L' else -1; ss = lambda q: (lambda t: t*t*(3 - 2*t))(np.clip(q, 0, 1)); g = ss((V[:, 0]*e - .125)/.06) * ss((V[:, 2] - cut_)/.05); w = w * g
            W.append(w)
        W = np.array(W); W /= W.sum(0); W[W < .02] = 0; W /= W.sum(0)
        for n, w in zip(bones, W):
            g = o.vertex_groups.new(name=n)
            for i in np.nonzero(w)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
        s._attach(o)
    def _attach(s, o):
        bpy.context.view_layer.update(); o.data.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)      # one shared rest space
        o.parent = s.root; m = o.modifiers.new('rig', 'ARMATURE'); m.object = s.arm; m.use_deform_preserve_volume = True; s.meshes.append(o)
    def _add(s, o, bones):
        if len(bones) == 1:
            o.vertex_groups.new(name=bones[0]).add(range(len(o.data.vertices)), 1., 'REPLACE'); s._attach(o)
        else: s._bind(o, bones)
    def _hand(s, x, kind):
        c = {'relaxed': (12, 22, 18), 'grip': (62, 78, 45), 'flat': (2, 4, 3), 'point': (62, 80, 50)}[kind]; H = [_ell((x*.185, -.002, .782), (.017, .038, .046)), _ell((x*.185, .0, .765), (.015, .04, .03))]
        # rest pose: palm faces the thigh, fingers point down, thumb forward (-Y); fingers curl towards the body
        for i in range(4):
            y = -.030 + i*.0205; L = (.034, .024, .019) if i in (1, 2) else (.030, .021, .017); p = Vector((x*.185, y, .745)); a = 0; r = .0092 - .0006*i; P = [p.copy()]
            q = (4, 6, 4) if kind == 'point' and i == 0 else c
            for l, b in zip(L, q): a += math.radians(b + i*2); p = p + Vector((-x*math.sin(a), 0, -math.cos(a)))*l; P.append(p.copy())
            for u, v in zip(P, P[1:]): H += [_ell(u.lerp(v, w), (r,)*3) for w in (0, .33, .66, 1)]
        g = kind in ('grip', 'point'); P = [Vector((x*.183, -.026, .795)), Vector((x*(.172 if g else .18), -.05, .765)), Vector((x*(.15 if g else .172), -.052, .742)), Vector((x*(.132 if g else .166), -.04, .727 if g else .717))]
        for u, v in zip(P, P[1:]): H += [_ell(u.lerp(v, w), (.0112 - .001*w,)*3) for w in (0, .33, .66, 1)]
        return H
    def _skirt(s, m, style, bu, hem):
        seg, V, F, W = 96, [], [], []; Z = [.985, .95, .9, .82, .7, .56, .42, .3, .2, .13, .10]; k = {'lungi': 1., 'skirt': 1.15, 'saree': 1.05}[style]
        for j, z in enumerate(Z):
            u = (Z[0] - z) / (Z[0] - Z[-1]); w0 = min(1, u/.12); rx = ((.128*(.93 if s.fem else 1) + .019*w0)*bu + .05*u**.7*k); ry = ((.091 + .014*w0)*bu + .075*u**.7*k)
            for i in range(seg):
                a = 2*math.pi*i/seg; f = 1 + u*(.05*math.sin(9*a + 1.5*math.sin(2*a)) + .025*math.sin(17*a + 1)) + (.09*u*math.exp(-((a - 4.45)/.2)**2) if style != 'skirt' else 0); V.append((rx*math.cos(a)*f, ry*math.sin(a)*f, z))
        n = len(Z); F = [(j*seg + i, j*seg + (i+1) % seg, (j+1)*seg + (i+1) % seg, (j+1)*seg + i) for j in range(n-1) for i in range(seg)]
        o = _obj('skirt', V, F, m, False); o.data.materials.append(hem)
        for p in o.data.polygons: p.material_index = 1 if p.index // seg >= n - 2 else 0
        o.data.shade_smooth(); g = {b: o.vertex_groups.new(name=b) for b in ('hips', 'hipL', 'hipR', 'knL', 'knR')}
        for v in o.data.vertices:
            x, y, z = v.co; lo = max(0, min(1, (.93 - z)/.3)); kn = max(0, min(1, (.5 - z)/.3)) * .75; L = max(0, min(1, .5 + x/.16))
            for b, w in (('hips', 1 - lo), ('hipL', lo*(1-kn)*L), ('hipR', lo*(1-kn)*(1-L)), ('knL', lo*kn*L), ('knR', lo*kn*(1-L))):
                if w > 0: g[b].add([v.index], w, 'REPLACE')
        s._attach(o); t = o.modifiers.new('thick', 'SOLIDIFY'); t.thickness = .006; t.offset = 1; sb = o.modifiers.new('sub', 'SUBSURF'); sb.levels = sb.render_levels = 1
    def _head(s, sk, ha, moustache, hs, cap, features, bu):
        z0 = s._P['neck'][2]; N = Vector((0, .008, z0)); fat = 1 + (bu - 1)*.5; E = lambda c, r: _ell(N + Vector(c), r); fem = s.fem
        P = [loft([(-.06, .056, .056), (.0, .05, .052), (.06, .049, .052, (0, .002)), (.13, .046, .05)], N), E((0, .014, .228), (.076, .096, .092)), E((0, -.018, .175), (.064*fat, .076, .085)), E((0, -.026, .118), ((.044 if fem else .051)*fat, .06, .04)), E((0, -.07, .096), (.018 if fem else .023, .018, .017))]
        P += [E((x*.036, -.056, .152), (.024*fat, .027, .024)) for x in (-1, 1)] + [E((0, -.076, .203), (.05, .019, .011))]
        P += [E((0, -.088 - (.015 if fem else .02)*u, .194 - .039*u), ((.0068 if fem else .0078) + .0028*u, .0105, .0115)) for u in (0, .25, .5, .75, 1)] + [E((x*(.009 if fem else .0112), -.099, .1535), (.0066, .009, .0068)) for x in (-1, 1)]
        P += [E((0, -.0885, .1275), (.022, .01, .0052)), E((0, -.0865, .1165), (.0185, .0105, .0062))]; P += [E((x*.079*(1 + (fat-1)*.5), .006, .172), (.008, .019, .031)) for x in (-1, 1)]
        h = _sculpt(P, .0042, 3, 'head', sk)
        for v in h.data.vertices:                                             # eye sockets
            for x in (-1, 1): d = ((v.co.x - x*.031)/.018)**2 + ((v.co.z - z0 - .181)/.0135)**2; v.co.y += .0085*math.exp(-d) if v.co.y < -.03 else 0
        L = lambda f: (lambda x, y, z: f(x, y - N.y, z - z0)); hd = ['neck']; s._bind(h, ['neck', 'spine'], 7)
        if features:
            wh, ir, pu, li = mat('#c9c0b4', .3, 0, 0, 1, 0), mat('#2a160c', .15, 0, 0, 1, 0), mat('#050404', .08, 0, 0, 1, 0), mat('#%02x%02x%02x' % tuple(int(255*max(0, min(1, c))) for c in s._lip), .45, 0, .1, 9, 0)
            for x in (-1, 1):
                c = N + Vector((x*.031, -.0725, .181)); s._add(bake(ball(.0128, c, wh)), hd); s._add(bake(ball(.0082, c + Vector((0, -.0074, .0004)), ir, (1, .72, 1))), hd); s._add(bake(ball(.0042, c + Vector((0, -.0116, .0004)), pu, (1, .5, 1))), hd)
                for up in (1, -1):                                          # lids: parts of a slightly larger ball
                    b = bake(ball(.0142, (0, 0, 0), sk)); cut = .0068 if up > 0 else .0092; V = [v.co.copy() for v in b.data.vertices]; F = [tuple(p.vertices) for p in b.data.polygons if min(V[i].z*up for i in p.vertices) > cut - .002]; bpy.data.objects.remove(b)
                    s._add(_obj('lid', [v + c for v in V], F, sk, False), hd); s.meshes[-1].data.shade_smooth()
                if fem or up: s._add(sweep_mesh([c + Vector((.0132*math.sin(a), -.0132*math.cos(a)*.98, .0062)) for a in (i*.2 - 1. for i in range(11))], .0009 if not fem else .0014, pu), hd)
            s._add(_patch(h, L(lambda x, y, z: min((.0052 if not fem else .0032) - abs(z - .2035 - .004*math.sin((abs(x) - .014)*70)), (abs(x) - .012)*.5, (.052 - abs(x))*.5)*500 if y < -.03 else -1), .0032, ha, 'brows', .5), hd)
            if fem: s._add(_patch(h, L(lambda x, y, z: 1 - (x*x + (z - .212)**2)/.0036**2 if y < -.05 else -1), .0012, mat('#c0141c', .5, 0, 0, 1, 0), 'bindi'), hd); [s._add(bake(ball(.0065, N + Vector((x*.086, .0, .142)), metal('#e0b040', .2, False))), hd) for x in (-1, 1)]
            s._add(_patch(h, L(lambda x, y, z: (1 - (x/.0215)**2 - ((z - .122)/.0095)**2)*3 if y < -.07 else -1), .0006, li, 'lips'), hd)
            if moustache: s._add(_patch(h, L(lambda x, y, z: min((.0058 - abs(z - .1375 + abs(x)*.16))*420, (.031 - abs(x))*140) if y < -.055 else -1), .0062, ha, 'moustache', .5), hd)
        if hs != 'bald':
            line = lambda y: _lerp(y, [(-.12, .25), (-.075, .247), (-.05, .232), (-.03, .2), (-.02, .165), (.0, .162), (.022, .2), (.034, .15), (.06, .1), (.1, .088)])
            if fem:                                                               # centre parting, swept to the sides over the ear tops
                hair = lambda x, y, z: min((z - line(y) - (.02 - .55*abs(x) if y < -.03 else 0))*55, (abs(x) - .0012)*160 if y < .05 and z > .2 else 9) if not (abs(x) > .072 and -.012 < y < .028 and z < .205) else -1
                s._add(_patch(h, L(hair), .0095, ha, 'hair', .12), hd)
            else: s._add(_patch(h, L(lambda x, y, z: (z - line(y) - .004*math.sin(x*160))*55 if not (abs(x) > .072 and -.012 < y < .028 and z < .205) else -1), .0135 if hs == 'short' else .011, ha, 'hair', .1), hd)
            if hs == 'bun': s._add(_sculpt([E((0, .118, .2), (.05, .038, .048)), E((0, .1, .2), (.034, .03, .034))], .005, 3, 'bun', ha), hd); s._add(bake(ring(.04, .009, N + Vector((0, .108, .2)), mat('#f4efe2', .8, 0, .2, 90, .6), 'Y')), hd)
            if hs == 'long': s._add(_sculpt([loft([(-.36, .012, .012, (0, .125)), (-.3, .021, .019, (0, .125)), (-.1, .03, .024, (0, .12)), (.08, .044, .032, (0, .09)), (.2, .06, .045, (0, .06))], N)], .007, 3, 'plait', ha), ['neck', 'spine'])
        if cap: s._add(_patch(h, L(lambda x, y, z: (z - .218 - .12*max(0, -y - .06))*40), .02, _cloth(cap), 'cap'), hd); s._add(bake(loft([(.226, .062, .05, (0, -.105)), (.232, .064, .052, (0, -.105))], N, _cloth(cap))), hd)
    _lip = (.42, .22, .17)

    # -- acting
    def pose(s, t, **rot):
        for n, a in rot.items(): key(s.j[n], 'rotation_quaternion', [(t, Euler([math.radians(x) for x in a]).to_quaternion())])
        return s
    def reach(s, t, side, target, palm=.09):
        sc = bpy.context.scene; sc.frame_set(int(round(fr(t)))); bpy.context.view_layer.update()
        S = s.j['spine'].matrix_world.inverted() @ Vector(target) - s.j['sh'+side].location; a, b = s.A, s.B + palm
        L = max(.14, min(S.length, a + b - .004)); phi = math.pi - math.acos(max(-1, min(1, (a*a + b*b - L*L) / (2*a*b)))); w = Vector((0, -b*math.sin(phi), -a - b*math.cos(phi)))
        q = w.rotation_difference(S); ax = S.normalized(); out = .35 * (1 if side == 'L' else -1) * min(1, phi)       # elbow drops slightly outwards
        key(s.j['el'+side], 'rotation_quaternion', [(t, Quaternion((1, 0, 0), -phi))]); key(s.j['sh'+side], 'rotation_quaternion', [(t, Quaternion(ax, out) @ q)])
        if S.length > a + b + .03: print(f'WARN reach: target is {S.length - a - b:.2f} m beyond the {side} hand')
        return s
    def look(s, t, target):
        sc = bpy.context.scene; sc.frame_set(int(round(fr(t)))); bpy.context.view_layer.update()
        d = s.j['spine'].matrix_world.inverted() @ Vector(target) - s.j['neck'].location - Vector((0, 0, .18)); yaw = max(-65, min(65, math.degrees(math.atan2(d.x, -d.y)))); pit = max(-35, min(40, math.degrees(math.atan2(-d.z, math.hypot(d.x, d.y)))))
        return s.pose(t, neck=(pit, 0, yaw))
    def walk(s, t0, t1, to, step=.62):
        """Walk in a straight line with arm swing and a small bob. Turn the person to the direction with face=."""
        p = Vector(s.root.location); d = Vector(to) - p; key(s.root, 'location', [(t0, p), (t1, p + d)], 'linear'); n = max(2, round(d.length / step)); g = .62 if any(o.name.startswith('skirt') for o in s.meshes) else 1.; T = (t1 - t0)/n
        for i in range(n + 1):
            t = t0 + T*i; e = 0 if i in (0, n) else 1; k = (1 if i % 2 else -1)*e
            s.pose(t, hipL=(-24*k*g, 0, 0), hipR=(24*k*g, 0, 0), knL=(6 + 10*(k < 0), 0, 0), knR=(6 + 10*(k > 0), 0, 0), shL=(20*k + 3, -7, 0), shR=(-20*k + 3, 7, 0), elL=(-22, 0, 0), elR=(-22, 0, 0), spine=(3*e, 0, 0))
            if i < n: m = 1 if i % 2 == 0 else -1; s.pose(t + T*.5, hipL=(-14 if m > 0 else 2, 0, 0), hipR=(-14 if m < 0 else 2, 0, 0), knL=(46*g if m > 0 else 4, 0, 0), knR=(46*g if m < 0 else 4, 0, 0))
        return s

def sweep_mesh(pts, r, m): return bake(sweep(pts, r, m, 8))

def _hairmat(color):
    key = ('hair', color)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat('hair'); c = hexc(color); n = _noise(nt, _coord(nt, (190, 26, 26)), 1., 4); nt.links.new(_ramp(nt, n, [(.35, _shade(c, .5)), (.7, _shade(c, 1.9))]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .42; _bump(nt, b, n, .7, .004); _mats[key] = m; return m

def _skin(color):
    c = hexc(color); Person._lip = tuple(min(1, x) for x in (lambda q: (q[0]*.86, q[1]*.62, q[2]*.62))([int(color.lstrip('#')[i:i+2], 16)/255 for i in (0, 2, 4)])); key = ('skin2', color)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat('skin'); n = _noise(nt, _coord(nt), 9, 4); nt.links.new(_ramp(nt, n, [(.3, _shade(c, .84)), (.6, c), (.8, _shade(c, 1.1))]), b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .5; b.inputs['Subsurface Weight'].default_value = .12; b.inputs['Subsurface Radius'].default_value = (.012, .005, .003); b.inputs['Subsurface Scale'].default_value = .4
    _bump(nt, b, _noise(nt, _coord(nt), 260, 2), .06, .001); _mats[key] = m; return m

def _cloth(color, check=None, k=1.):
    """Woven cloth with soft creases; check=second colour gives a chequered pattern."""
    key = ('cloth2', color, check, k)
    if key in _mats: return _mats[key]
    m, nt, b = _newmat('cloth'); c = _shade(hexc(color), k); v = _coord(nt); n = _noise(nt, v, 7, 5); col = _ramp(nt, n, [(.3, _shade(c, .78)), (.6, c), (.8, _shade(c, 1.12))])
    if check:
        s = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(v, s.inputs[0]); mx = col
        for ax in ('X', 'Z'):
            a = nt.nodes.new('ShaderNodeMath'); a.operation = 'PINGPONG'; a.inputs[1].default_value = .02; nt.links.new(s.outputs[ax], a.inputs[0]); g = nt.nodes.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .0145; nt.links.new(a.outputs[0], g.inputs[0]); h = nt.nodes.new('ShaderNodeMath'); h.operation = 'MULTIPLY'; h.inputs[1].default_value = .65; nt.links.new(g.outputs[0], h.inputs[0])
            q = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(h.outputs[0], q.inputs[0]); nt.links.new(mx, q.inputs[1]); q.inputs[2].default_value = hexc(check); mx = q.outputs[0]
        col = mx
    nt.links.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .88
    if 'Sheen Weight' in b.inputs: b.inputs['Sheen Weight'].default_value = .25
    w = nt.nodes.new('ShaderNodeTexNoise'); w.inputs['Scale'].default_value = 7; w.inputs['Detail'].default_value = 2; w.inputs['Distortion'].default_value = 1.6; nt.links.new(_coord(nt, (1, 1, .55)), w.inputs['Vector'])
    _bump(nt, b, w.outputs[0], .55, .02); _mats[key] = m; return m

# ------------------------------------------------------------ render setup
def setup(w, h, samples, dur, blur=True):
    s = bpy.context.scene; _cam.clear(); _cam['dur'] = dur
    ids = [e.identifier for e in s.render.bl_rna.properties['engine'].enum_items] if hasattr(s.render.bl_rna.properties['engine'], 'enum_items') else []
    for e in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try: s.render.engine = e; break
        except TypeError: continue
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100; s.render.fps = FPS
    e = s.eevee; e.taa_render_samples = samples
    for k, v in (('use_raytracing', True), ('use_shadows', True), ('use_gtao', True), ('shadow_ray_count', 1), ('shadow_step_count', 6)):
        if hasattr(e, k): setattr(e, k, v)
    s.render.use_motion_blur = blur; s.render.motion_blur_shutter = .5
    s.view_settings.view_transform = 'AgX'
    for look in ('AgX - Punchy', 'AgX - Medium High Contrast', 'None'):
        try: s.view_settings.look = look; break
        except TypeError: continue
    s.view_settings.exposure = .55
    s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 95; s.render.use_persistent_data = True
