"""Renders 4 stills that touch the parts of the kit most videos need. blender -b --factory-startup -P kit_test.py -- <outdir> <scene 0-3>"""
import sys, os, math; sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'kit')); import mk as k, bpy
out, which = sys.argv[sys.argv.index('--')+1:][:2]; which = int(which); k.FONT = os.path.join(H, '../assets/fonts/ExplainerBaloo.ttf'); k.reset(); k.setup(540, 960, 16, 3)
T = 1.5
def street(kind):
    k.sky(kind); k.ground(k.soil()); k.compound_wall(-9, 9, 5); k.building((-4, 11, 0), floors=3); k.building((4, 12, 0), color='#ecd9a8', floors=2); k.tree((2.2, 6.5, 0), 6); k.palm((-3, 6.6, 0), 6.5); k.power_line([(-8, 4.2), (-.6, 4.2), (8, 4.2)], 6)
    k.grass(k.scatter(220, (-6, 6), (4.2, 4.8))); k.rocks(k.scatter(2600, (-3, 3), (-1, 2), .03), .045)
if which == 0:
    street('day'); a = k.Person((-.45, .3, 0), face=60, shirt='#1f4fa0', style='shorts', lower='#3a3a40'); b = k.Person((.55, .4, 0), face=-50, shirt='#1d6b3a', cap='#c8322a', style='pants', lower='#4a4238')
    bar = k.cyl(.03, 1.1, (.05, 0, 1.0), k.metal(), 'X'); [p.reach(0, s, t) for p, s, t in ((a, 'R', (-.3, 0, 1.0)), (a, 'L', (-.15, 0, 1.0)), (b, 'L', (.35, 0, 1.0)))]; b.pose(0, neck=(0, 0, 15)); k.camera([(0, (0, -4.2, 1.4), (0, 0, 1.15), 50)])
elif which == 1:
    street('night'); k.lamp((0, -1.5, 3), (0, 0, 0), 120, 1, '#ffcf8a'); w = k.group('car', [k.box((1.6, .7, .35), (0, 0, .55), k.paint('#c62d2d'), .08), k.box((.8, .62, .3), (-.05, 0, .85), k.glass('#203040', .6), .08), *[k.lathe([(.12, -.07), (.2, -.07), (.22, -.04), (.22, .04), (.2, .07), (.12, .07)], (x, y, .22), k.rubber(), 'Y') for x in (-.5, .5) for y in (-.33, .33)], k.text3d('KIT 42', .16, (0, -.36, .55), k.mat('#ffffff'))]); k.puffs((-.85, 0, .4), (-1, 0, .3), -2, 9, 20, 1.2, (.03, .2), .8)
    m = k.Person((1.35, .2, 0), face=-20); m.walk(0, 3, (1.35, -.6, 0)); k.camera([(0, (.6, -3.6, 1.5), (.2, 0, .8), 42)])
elif which == 2:
    k.sky('studio', clouds=0); k.ground(k.wood(), 5); sh = k.group('case', [k.box((.5, .3, .3), (0, 0, .2), k.paint('#2f6fb0'), .03)]); k.xray(sh, 0, 1, .16)
    k.spin(k.gear(.1, 18, .03, (-.09, 0, .2), k.metal('#c99a3c')), 'Y', .5); k.gear(.06, 11, .03, (.075, 0, .2), k.metal()); k.spring(.03, .005, .16, 7, (.07, 0, .2), k.metal('#ff7a1a'), 'X'); k.bolts(k.circle_pts(.05, 6, 'Y', (-.09, -.016, .2)), .007, .005, axis='Y'); k.pop(k.arrow3d([(-.2, -.2, .42), (0, -.25, .5), (.2, -.2, .42)], .008), .5)
    c = k.cutaway(k.tube(.06, .045, .3, (0, -.25, .06), k.metal(), 'X'), (.4, .2, .2), (0, -.35, .06)); k.flow([(-.15, -.25, .06), (.15, -.25, .06)], 14, .5, .008); k.camera([(0, (.25, -1.15, .75), (0, 0, .19), 50)], fstop=8); k.whip('in')
else:
    k.sky('golden', sun_from=20); k.ground(k.asphalt()); k.room(4, 3, 3, k.tiles('#a8452c', '#c9b8a2', .24, 'XZ', True), k.tiles()); p = k.Person((0, .2, 0), face=12); p.pose(0, spine=(8, 0, 0)); p.reach(0, 'R', (-.35, -.35, 1.25)); k.ball(.05, (-.35, -.35, 1.25), k.plastic('#ffd21f')); k.box((.7, .4, .75), (.75, 0, .375), k.wood()); k.lathe([(0, .75), (.1, .75), (.14, .85), (.06, .98), (.08, 1.02)], (.75, 0, 0), k.mat('#b5542c')); k.extrude([(-.2, 0), (.2, 0), (.1, .3), (-.1, .3)], .1, (-.9, .3, 0), k.concrete()); k.camera([(0, (0, -3.1, 1.35), (0, 0, 1), 48)])
s = bpy.context.scene; s.frame_set(int(k.fr(T))); [f(T) for f in k._callbacks]; s.render.filepath = os.path.join(out, f'kit{which}.jpg'); bpy.ops.render.render(write_still=True); print('KIT_OK', which)
