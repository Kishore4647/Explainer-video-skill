"""Runs inside Blender: blender -b --factory-startup -P driver.py -- job.json"""
import sys, os, json, time, traceback, importlib.util
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mk, track

class Shot:
    """Passed to every shot function. All helpers return seconds relative to the shot start."""
    def __init__(s, d, words): s.__dict__.update(d); s.dur = d['end'] - d['start']; s._w = words
    def w(s, i, end=False): return s._w[i]['e' if end else 's'] - s.start     # when word i is spoken
    def abs(s, t): return t - s.start                                          # absolute audio time

def turntable(scene):
    """Four sides and a close-up of everything the asset function built (sky, stars and ground do not count)."""
    if not scene.world: mk.sky('studio')
    bpy.context.view_layer.update(); P = [o.matrix_world @ Vector(b) for o in scene.objects if o.type in ('MESH', 'CURVE', 'FONT') and o.name.split('.')[0] not in ('stars', 'ground', 'halo', 'air', 'puff', 'backdrop') for b in o.bound_box]
    lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = (lo + hi) / 2; r = max((hi - lo).length / 2, .01); K = []
    for i, (az, el, k) in enumerate(((-25, 12, 3.3), (65, 12, 3.3), (155, 12, 3.3), (-40, 50, 3.3), (-20, 8, 1.35))):
        a, e = mk.math.radians(az - 90), mk.math.radians(el); K.append((i / mk.FPS, c + Vector((mk.math.cos(a)*mk.math.cos(e), mk.math.sin(a)*mk.math.cos(e), mk.math.sin(e))) * r * k, c, 50))
    mk.camera(K, ease='const'); scene.render.use_motion_blur = False

def load(p):
    sp = importlib.util.spec_from_file_location('scene', p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

job = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf8'))
sys.path.insert(0, job['project']); mk.FPS = job['fps']; mk.FONT = job['font']; bad = 0
for d in job['shots']:
    t0 = time.time(); S = Shot(d, job['words']); out = d['out']; os.makedirs(out, exist_ok=True)
    try:
        mk.reset(); w, h = d['size']; mk.setup(w, h, job['samples'], S.dur, job['blur'])
        sc = load(os.path.join(job['project'], 'scene.py')); fn = getattr(sc, ('asset_' if d.get('asset') else 'shot_') + d['id'])
        fn(mk) if d.get('asset') else fn(mk, S)
        scene = bpy.context.scene
        if d.get('asset'): turntable(scene)
        if not scene.camera: raise RuntimeError(f"shot_{d['id']} never called k.camera()")
        if not scene.world: mk.sky('studio')
        pts = {n: [] for n in mk._anchors}; want = set(d['frames']); mo = track.Track() if d.get('track') else None
        for f in range(1, d['track'] + 1) if mo else d['frames']:       # a draft follows every frame but draws only some
            for _ in range(600):                      # render.py asks for a pause when the graphics card is hot
                if not os.path.exists(job['pause']): break
                time.sleep(1)
            t = (f - 1) / job['fps']; scene.frame_set(f)
            for cb in mk._callbacks: cb(t)
            bpy.context.view_layer.update()
            for n, (o, off) in mk._anchors.items():
                p = world_to_camera_view(scene, scene.camera, o.matrix_world @ off)
                pts[n].append([f, round(p.x, 4), round(1 - p.y, 4), round(p.z, 3)])
            if mo: mo.add(scene)
            if f not in want: continue
            path = os.path.join(out, f'{f:05d}.jpg'); tmp = os.path.join(out, 'tmp.jpg')
            scene.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, path)
        if mo: mo.save(os.path.join(out, 'motion.npz'))
        json.dump(pts, open(os.path.join(out, 'anchors.json'), 'w'))
        open(os.path.join(out, 'done.txt'), 'w').write(d['hash']); open(os.path.join(out, 'key.txt'), 'w').write(d.get('key', ''))
        print(f"SHOT_OK {d['id']} {len(d['frames'])} frames {time.time()-t0:.1f}s", flush=True)
    except Exception:
        bad += 1; print(f"SHOT_FAIL {d['id']}\n{traceback.format_exc()}", flush=True)
sys.exit(1 if bad else 0)
