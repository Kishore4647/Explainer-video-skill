"""Stills of the environments. blender -b --factory-startup -P env_test.py -- <outdir> <name>"""
import sys, os, math; sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'kit')); import mk as k, space as sp, env as ev, bpy
out, which = sys.argv[sys.argv.index('--')+1:][:2]; k.FONT = os.path.join(H, '../assets/fonts/ExplainerBaloo.ttf'); k.reset(); k.setup(960, 540, 12, 3); D = 3
def spacey(): ev.space(); ev.dust(); sp.planet('earth', 1.2, (.9, 1, -.2), face_lon=78); g = ev.spark(.08); g.location = (-1.6, 0, .4); k.camera([(0, (0, -5.5, .4), (0, 0, 0), 40)])
def sun(): ev.space(seed=8); ev.sun_surface(6, (0, 7, -5)); g = ev.spark(.1, 1.6, (0, -.6, .8)); g.location = (1, -1, 1.4); k.camera([(0, (0, -8, 1.2), (0, 0, .8), 36)])
def jupiter(): ev.space(-65, 10, seed=11); ev.gas_giant('jupiter', 2.2, (.9, 1, 0)); sp.planet('rock', .16, (-2.2, -.6, .5)); k.camera([(0, (0, -7, .5), (0, 0, 0), 40)])
def saturn(): ev.space(-50, 22, seed=14, glow='#8a78c8'); ev.gas_giant('saturn', 1.35, (0, 1, 0), storm=False, rings=True, tilt=20, lean=18); k.camera([(0, (0, -7.5, .6), (0, 0, 0), 40)])
def belt(): ev.space(-70, 20, seed=17); ev.asteroids(); k.camera([(0, (0, -7, .4), (0, 0, 0), 38)])
def night(): ev.terrace('night'); p = k.Person((-.6, .4, 0), face=180, shirt='#3b6ea8'); k.camera([(0, (.4, -6.4, 1.7), (.2, 3, 2.3), 30)])
def dawn(): ev.terrace('dawn', sun_from=160); k.Person((.8, .6, 0), face=170, shirt='#a8433b', style='saree', hair_style='bun', lower='#d9a02e', moustache=False); k.camera([(0, (-.6, -5.6, 1.7), (.2, 3, 1.8), 32)])
globals()[which](); s = bpy.context.scene; s.frame_set(round(k.fr(1.2))); [f(1.2) for f in k._callbacks]; s.render.filepath = os.path.join(out, f'env_{which}.jpg'); bpy.ops.render.render(write_still=True); print('ENV_OK', which)
