"""Stills of people. blender -b --factory-startup -P people_test.py -- <outdir> <0-3>"""
import sys, os, time; sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'kit')); import mk as k, bpy
out, n = sys.argv[sys.argv.index('--')+1:][:2]; n = int(n); k.reset(); k.setup(640, 960, 14, 3); k.sky('day', sun_from=-40); k.ground(k.soil()); k.compound_wall(-6, 6, 3); T = 1.5; t0 = time.time()
if n == 0:
    p = k.Person((-.27, 0, 0), 14, shirt='#d8d3c4', check='#4a78b0', towel='#c23a2a'); q = k.Person((.27, .05, 0), -14, shirt='#a3213c', lower='#e0a526', style='saree', hair_style='bun', moustache=False, skin_c='#9a6440'); k.camera([(0, (0, -1.75, 1.6), (0, 0, 1.5), 50)])
elif n == 1:
    k.Person((-.85, 0, 0), 20, towel='#c23a2a', shirt='#e9e6dc'); k.Person((-.28, .1, 0), 0, style='pants', shirt='#1d6b3a', lower='#3a4152', cap='#e0b020', build=1.15); k.Person((.3, 0, 0), -10, style='saree', shirt='#a3213c', lower='#e0a526', hair_style='bun', moustache=False); k.Person((.85, .05, 0), -25, style='shorts', shirt='#2f5fa8', lower='#4a4238', moustache=False, scale=.86); k.camera([(0, (0, -4.6, 1.3), (0, 0, .88), 50)])
elif n == 2:
    p = k.Person((-.42, 0, 0), 78, style='pants', shirt='#e07a1f', lower='#2c3444', hands='grip', cap='#e0b020'); bar = k.cyl(.018, 1.0, (.12, -.02, .98), k.metal(), 'X')
    p.pose(0, spine=(14, 0, 0), hipL=(-22, 0, 0), knL=(24, 0, 0), hipR=(12, 0, 0), knR=(10, 0, 0)); p.reach(0, 'R', (-.02, -.02, .98)); p.reach(0, 'L', (.12, -.02, .98)); p.look(0, (.6, 0, .9))
    q = k.Person((.75, .9, 0), 90, style='lungi'); q.root.location.x = .2; q.walk(0, 3, (1.4, .9, 0)); k.camera([(0, (.3, -3.4, 1.2), (.15, 0, .9), 45)])
else:
    p = k.Person((0, 0, 0), 180, towel='#c23a2a', shirt='#ece8dc'); p.reach(0, 'R', (.28, .42, 1.62)); k.box((.5, .06, .5), (.3, .52, 1.6), k.metal(), .01); h = k.Person((-.62, .1, 0), 100, style='pants', hands='point', moustache=False, shirt='#7a3fa0'); h.reach(0, 'R', (-.12, .02, 1.42)); k.camera([(0, (-.3, -3.0, 1.55), (-.2, 0, 1.15), 48)])
print('BUILD', round(time.time()-t0, 1)); s = bpy.context.scene; s.frame_set(int(k.fr(T))); [f(T) for f in k._callbacks]; s.render.filepath = os.path.join(out, f'people{n}.jpg'); bpy.ops.render.render(write_still=True); print('PEOPLE_OK', n)
