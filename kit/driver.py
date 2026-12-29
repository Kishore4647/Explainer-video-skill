"""Runs inside Blender: blender -b --factory-startup -P driver.py -- job.json"""
import sys, os, json, time, traceback, importlib.util
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mk

class Shot:
    """Passed to every shot function. All helpers return seconds relative to the shot start."""
    def __init__(s, d, words): s.__dict__.update(d); s.dur = d['end'] - d['start']; s._w = words
    def w(s, i, end=False): return s._w[i]['e' if end else 's'] - s.start     # when word i is spoken
    def abs(s, t): return t - s.start                                          # absolute audio time

def load(p):
    sp = importlib.util.spec_from_file_location('scene', p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m

job = json.load(open(sys.argv[sys.argv.index('--') + 1], encoding='utf8'))
sys.path.insert(0, job['project']); mk.FPS = job['fps']; mk.FONT = job['font']; bad = 0
for d in job['shots']:
    t0 = time.time(); S = Shot(d, job['words']); out = d['out']; os.makedirs(out, exist_ok=True)
    try:
        mk.reset(); w, h = d['size']; mk.setup(w, h, job['samples'], S.dur, job['blur'])
        sc = load(os.path.join(job['project'], 'scene.py')); fn = getattr(sc, 'shot_' + d['id'])
        fn(mk, S)
        scene = bpy.context.scene
        if not scene.camera: raise RuntimeError(f"shot_{d['id']} never called k.camera()")
        if not scene.world: mk.sky('studio')
        track = {n: [] for n in mk._anchors}
        for f in d['frames']:
            for _ in range(600):                      # render.py asks for a pause when the graphics card is hot
                if not os.path.exists(job['pause']): break
                time.sleep(1)
            t = (f - 1) / job['fps']; scene.frame_set(f)
            for cb in mk._callbacks: cb(t)
            bpy.context.view_layer.update()
            for n, (o, off) in mk._anchors.items():
                p = world_to_camera_view(scene, scene.camera, o.matrix_world @ off)
                track[n].append([f, round(p.x, 4), round(1 - p.y, 4), round(p.z, 3)])
            path = os.path.join(out, f'{f:05d}.jpg'); tmp = os.path.join(out, 'tmp.jpg')
            scene.render.filepath = tmp; bpy.ops.render.render(write_still=True); os.replace(tmp, path)
        json.dump(track, open(os.path.join(out, 'anchors.json'), 'w'))
        open(os.path.join(out, 'done.txt'), 'w').write(d['hash'])
        print(f"SHOT_OK {d['id']} {len(d['frames'])} frames {time.time()-t0:.1f}s", flush=True)
    except Exception:
        bad += 1; print(f"SHOT_FAIL {d['id']}\n{traceback.format_exc()}", flush=True)
sys.exit(1 if bad else 0)
