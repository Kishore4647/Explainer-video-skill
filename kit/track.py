"""Records where every moving thing really is on every frame, for scripts/motion.py. Changes nothing in the scene."""
import numpy as np, bpy
from mathutils import Vector
JOINTS = {'root', 'hips', 'neck', 'elL', 'elR', 'wrL', 'wrR', 'knL', 'knR'}
base = lambda o: o.name.split('.')[0]

class Track:
    def __init__(s):
        s.items = []; s.rows = []; s.cam = []
        for o in bpy.context.scene.objects:
            if o.type in ('MESH', 'CURVE', 'FONT'):
                B = [Vector(b) for b in o.bound_box]; c = sum(B, Vector()) / 8; s.items.append((o, c, max((b - c).length for b in B), o, 'part', o.name))
            elif o.type == 'EMPTY' and base(o) in JOINTS:                     # people are skinned: their joints carry the motion
                r = o
                while r and base(r) != 'root': r = r.parent
                skin = next((m for m in r.children if m.type == 'MESH'), None) if r else None
                if skin: s.items.append((o, Vector(), .1, skin, 'ride' if base(o) == 'root' and r.parent else base(o), r.name))
    def add(s, scene):
        cam = scene.camera; M = cam.matrix_world; inv = M.inverted(); k = cam.data.lens / 36; look = -M.col[2].xyz.normalized(); row = []
        for o, c, r, skin, _, _ in s.items:
            w = o.matrix_world; p = w @ c; q = inv @ p; d = max(-q.z, 1e-3); z = w.median_scale; row.append((*p, k*q.x/d, k*q.y/d, k/d, r*z*k/d, float(not skin.hide_render and z > .02 and q.z < 0)))
        s.rows.append(row); s.cam.append((*M.translation, *look, k))
    def save(s, path):
        A = np.array(s.rows, 'f4').reshape(len(s.rows), len(s.items), 8); keep = np.array([it[4] != 'part' or np.ptp(A[:, i, :3]) > 1e-4 or np.ptp(A[:, i, 7]) > 0 or A[:, i, 6].max() > .02 for i, it in enumerate(s.items)], bool)      # still parts stay too: sync.py asks what is in view
        np.savez_compressed(path, a=A[:, keep], kind=np.array([it[4] for i, it in enumerate(s.items) if keep[i]], 'U40'), who=np.array([it[5] for i, it in enumerate(s.items) if keep[i]], 'U64'), cam=np.array(s.cam, 'f4'))
