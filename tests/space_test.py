"""Stills of the space pack. blender -b --factory-startup -P space_test.py -- <outdir> <0-5>"""
import sys, os; sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'kit')); import mk as k, bpy, space as sp
out, n = sys.argv[sys.argv.index('--')+1:][:2]; n = int(n); k.FONT = os.path.join(H, '../assets/fonts/ExplainerBaloo.ttf'); k.reset(); k.setup(540, 960, 12, 3)
if n == 0:
    sp.deep_space(-55); e = sp.planet('earth', 1.2, face_lon=78); s = sp.satellite(.16); sp.orbit_line(1.75, 0, incl=25, dashed=True); sp.in_orbit(s, 8, 1.75, 0, incl=25, phase=.6); m = sp.planet('moon', .33, (1.1, 3, 1.9)); k.camera([(0, (0, -6.4, 1.2), (0, 0, .2), 50)])
elif n == 1:
    sp.deep_space(-40, stars=600); g = sp.rocket(4, .25, cut=True, loc=(-.55, 0, 0)); h = sp.rocket(4, .25, loc=(.65, 0, 0)); h['fairL'].location.x -= .22; h['fairR'].location.x += .22; k.lamp((1, -4, 3), (0, 0, 2), 150, 2); k.camera([(0, (0, -8.2, 2.4), (0, 0, 2.05), 58)])
elif n == 2:
    k.sky('day'); k.ground(k.soil(), z=-.35); sp.launch_tower(); g = sp.rocket(4, .25); g['all'].location.z = .9; sp.flame(.24, 1.0, parent=g['all'], loc=(0, 0, .1)); k.puffs((.1, -.2, -.1), (1, -.3, .25), -3, 9, 40, 2, (.15, .7), 1.8, .35, '#f1ece4', 1.2); k.puffs((-.1, -.2, -.1), (-1, -.3, .25), -3, 9, 40, 2, (.15, .7), 1.8, .35, '#f1ece4', 1.2); k.camera([(0, (1.6, -8, .9), (0, 0, 2.3), 50)])
elif n == 3:
    sp.deep_space(50, 25, stars=700); sp.surface('moon'); a = sp.astronaut((-.4, 0, .03), 25); a.reach(0, 'R', (-.75, -.45, 1.25)); sp.planet('earth', 3, (9, 40, 17), face_lon=78); k.camera([(0, (0, -4.4, 1.3), (0, 0, 1.25), 45)])
elif n == 4:
    sp.deep_space(-60, fill=.1); c = sp.capsule(.6, (0, 0, .3)); c.rotation_euler = (0, .35, 0); sp.plasma(c, .6); k.camera([(0, (.2, -5, .3), (0, 0, .75), 50)])
else:
    sp.deep_space(-30, 15); sp.planet('saturn', .55, (0, 0, 1.75), tilt=14); sp.planet('jupiter', .6, (-.62, 0, .2)); sp.planet('mars', .4, (.72, 0, .3)); b = sp.black_hole(.32, (0, 0, -1.25)); b.rotation_euler = (.0, .15, 0); k.camera([(0, (0, -7, 1), (0, 0, .25), 50)])
s = bpy.context.scene; s.frame_set(46); [f(1.5) for f in k._callbacks]; s.render.filepath = os.path.join(out, f'space{n}.jpg'); bpy.ops.render.render(write_still=True); print('SPACE_OK', n)
