"""Stills of the history pack. blender -b --factory-startup -P history_test.py -- <outdir> <0-11> [time, e.g. 0.8]"""
import sys, os, time; sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'kit')); import mk as k, bpy, history as hs
out, n = sys.argv[sys.argv.index('--')+1:][:2]; n = int(n); k.FONT = os.path.join(H, '../assets/fonts/ExplainerBaloo.ttf'); k.reset(); k.setup(540, 960, 12, 3); T = 1.5; t0 = time.time()
if n not in (4, 5, 8): k.sky(('day', 'golden', 'morning')[n % 3], sun_from=-40); k.ground(k.soil())
if n == 0:                                                  # temple towers
    hs.gopuram(15, loc=(-3.6, 6, 0)); hs.vimana(15, loc=(5.2, 12, 0)); hs.elephant((1.2, -3, 0), 60); k.camera([(0, (0, -20, 2.2), (.3, 0, 6.4), 38)])
elif n == 1:                                                # fort
    g = hs.fort_gate(); k.turn(g['doorL'], 'Z', [(0, 0), (2, -70)]); k.turn(g['doorR'], 'Z', [(0, 0), (2, 70)]); hs.fort_wall(-18, -6.6, .4); hs.fort_wall(6.6, 9.5, .4, section=True); hs.flag((-2, 0, 7.4), 3); hs.person('guard', (-2.1, -2.2, 0), 10); hs.person('guard', (2.1, -2.2, 0), -10, color='#6b1f2a'); k.camera([(0, (6, -19, 3), (1.2, 0, 4.2), 42)])
elif n == 2:                                                # raising stone
    w = hs.masonry(5, 3, .7, (-1, 3.2, 0)); hs.build_up(w, 0, 3); hs.scaffold(5, 3.4, loc=(-1, 2.2, 0)); g = hs.on_rollers((1.5, 1, .8), (-1.6, -.6, 0), (1.4, -.6, 0), 0, 3); h = hs.shear_legs(4.4, (2.2, 1.2, 0)); h['lift'](0, 3, 1.6)
    p = hs.person('mason', (2.1, -.9, 0), 90); p.pose(0, spine=(18, 0, 0), hipL=(-26, 0, 0), knL=(20, 0, 0), hipR=(16, 0, 0)); p.reach(1.5, 'R', (2.45, -.7, 1.0)); p.reach(1.5, 'L', (2.5, -.85, .95)); hs.rope(g, p.j['wrR'], .02); k.camera([(0, (.6, -9, 2.2), (.4, 0, 1.6), 42)])
elif n == 3:                                                # people
    for i, r in enumerate(('king', 'queen', 'soldier', 'guard')): hs.person(r, (-.9 + i*.62, 0, 0), 14 - i*9)
    for i, r in enumerate(('archer', 'mason', 'sailor', 'merchant')): hs.person(r, (-1.15 + i*.78, 1.7, .75), 10 - i*7)
    k.box((4, 1, .75), (0, 1.8, .375), hs.stone('granite')); k.camera([(0, (0, -4.7, 1.5), (0, 0, 1.25), 46)])
elif n == 4:                                                # ship at sea
    k.sky('golden', sun_from=-60); hs.sea(); g = hs.ship(loc=(0, 0, 0)); hs.bob(g['all']); g['all'].rotation_euler[2] = .5; f = hs.ship(rig='square', masts=3, loc=(9, 26, 0)); k.camera([(0, (2, -17, 2.4), (0, 0, 3.2), 40)])
elif n == 5:                                                # cut ship
    k.sky('day', sun_from=-30); g = hs.ship(cut=True); hs.cut_sea(g); k.camera([(0, (1, -26, 3.5), (0, 0, 2.6), 48)])
elif n == 6:                                                # cannon, whole and cut
    hs.fort_wall(-7, 7, 5, 4); g = hs.cannon(loc=(-1.1, 1.6, 0)); hs.fire(g, 1.35); hs.cannon(loc=(-1.1, 0, .0), cut=True); k.camera([(0, (.2, -5.6, 1.5), (.1, .5, .9), 46)])
elif n == 7:                                                # army
    hs.crowd(hs.ranks(7, 8, 1., 1.5, (0, 5)), [dict(role='soldier'), dict(role='soldier', color='#24365e', lower='#24365e', build=1.12)], face=0); hs.fort_wall(-16, 16, 22, 6, kind='red'); hs.elephant((-2.6, 13, 0), to=(-2.6, 9, 0), howdah=True); h = hs.horse((2.6, .5, 0), to=(1.9, -3.5, 0)); hs.ride(hs.person('guard', arms=False), h); k.camera([(0, (1.5, -9, 2.6), (0, 2, 1.7), 42)])
elif n == 8:                                                # hall by torchlight, sewn planks
    k.sky('night'); k.ground(k.soil()); hs.hall(3, 4, 2.4); [hs.torch((x, -3.2, .6), light=60) for x in (-1.2, 1.2)]; k.lamp((0, -7, 5), (0, 0, 2), 250, 3, '#7f9bff'); hs.sewn_planks(3, 1.6, (0, -5.2, 1.0)); k.camera([(0, (0, -9.4, 1.8), (0, 0, 1.9), 42)])
elif n == 11:                                               # ramp, stone gateway, square rig
    hs.ramp(9, 3, 3, (-8, 3, 0)); k.group('w', hs.masonry(4, 3, 3, (3, 3, 0), kind='laterite')); hs.gopuram(12, tiers=4, loc=(3, 14, 0), style='stone', kind='sandstone', kalasams=3); hs.ship(9, 3, 1, .9, 2, 'square', loc=(0, -4, 1.2)); k.camera([(0, (0, -24, 4), (0, 0, 4), 40)])
elif n == 10:                                               # riders and work animals
    h = hs.horse((-.9, -1.5, 0), to=(-.2, -2.1, 0)); hs.ride(hs.person('guard', arms=False), h); e = hs.elephant((1, 2.2, 0), to=(0, 1.5, 0), howdah=True, harness=True); hs.ride(hs.person('villager', style='shorts'), e, 'neck'); b = hs.bullock((-1.5, .4, 0), 50); hs.crowd([(-1.6 + i*.7, 5, 0) for i in range(6)], [dict(role='villager'), dict(role='merchant')], 'cheer'); k.camera([(0, (-3.4, -8.2, 2), (0, 0, 1.75), 50)])
else:                                                       # trebuchet and animals
    g = hs.trebuchet((-1, 4, 0)); rel = g['throw'](1.0); print('release', round(rel, 2)); b = hs.bullock((-1.9, -1, 0), to=(1, -1, 0)); hs.horse((2.6, -.4, 0), 70); k.camera([(0, (2, -17, 2.8), (2, 1, 3.6), 36)])
print('BUILD', round(time.time() - t0, 1), sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')); s = bpy.context.scene; T = float(sys.argv[-1]) if '.' in sys.argv[-1] and len(sys.argv) - sys.argv.index('--') > 3 else T; s.frame_set(round(k.fr(T))); [f(T) for f in k._callbacks]; s.render.filepath = os.path.join(out, f'hist{n}.jpg'); bpy.ops.render.render(write_still=True); print('HISTORY_OK', n)
