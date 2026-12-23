"""things added after the 360s were rendered, without rendering the 360s again.
  extras.py props <out> [preview]          crops of the flooded station around the swan boat and the duck ramp. pack.py feathers them in
  extras.py tiles <out> <who> [preview]    little transparent flipbooks of everybody who moves, one per spot they can be seen from
who: commuter, hat, fisher, queue, rider, cardinal, goldfinch, jay, robin, swanbird, tree1-4, duck, duckling"""
import sys; from render import *; import animals; from animals import *
what, out = sys.argv[1:3]; PV = sys.argv[-1] == 'preview'; os.makedirs(out, exist_ok=True); EV = {'dead': .6, 'live': .9, 'ride': .8}
if what == 'props':
    build('dead'); lights('dead'); write_geo(PROXY, f'{out}/dead.geo'); S = Shots(out, 'props', .6, 4 if PV else 1)
    sw = Matrix.Translation((SWAN[0], SWAN[1], W)) @ Matrix.Rotation(math.pi/2+SWAN[2], 4, 'Z'); B = {'swan': [sw @ Vector((x, y, z)) for x in (-1.75, 0, 1.0, 1.65) for y in (-.85, .85) for z in (-.35, .9, 2.05)]+[Vector((-4.6, 32.4, .15))], 'ramp': [Vector((RAMP[0]+x, RAMP[1]+y, z)) for x in (-.4, .95) for y in (-.25, 1, 2.35) for z in (-.75, 0, 1.2)]}
    LOOK = {'mezz': (.10, -.12), 'foot': (.12, -.05), 'bench': (-.12, -.07), 'edge': (-.62, -.05), 'phone': (.62, -.06)}
    for n in ('mezz', 'foot', 'bench', 'edge', 'phone'):
        for m in (0, 1):
            p = Vector(NODES[n]); q = Vector((p.x, p.y, 2*W-p.z)) if m else p
            for k, pts in B.items():
                a = [(math.atan2(d.x, d.y), math.atan2(d.z, math.hypot(d.x, d.y))) for d in (b-q for b in pts)]; ys = [y for y, _ in a]; c = ys[0]; ys = [c+(y-c+math.pi) % (2*math.pi)-math.pi for y in ys]; pad = .02+.03/max(.5, (Vector(pts[0])-q).length/8); y0, y1, p0, p1 = min(ys)-pad, max(ys)+pad, min(b for _, b in a)-pad, max(b for _, b in a)+pad
                if y0 < -math.pi or y1 > math.pi: y0, y1 = max(y0, -math.pi+.001), min(y1, math.pi-.001)
                if m and k == 'ramp': continue
                S.shoot(f'prop_{k}_dead_{n}_{"em"[m]}', NODES[n], 2048 if m else 5120, 24 if m else 48, (y0, y1, p0, p1), mirror=bool(m))
                if not m:   # the close-up layer too, where they overlap
                    L = LOOK[n]; b = (max(y0, L[0]-.76), min(y1, L[0]+.76), max(p0, L[1]-.51), min(p1, L[1]+.51))
                    if b[1]-b[0] > .02 and b[3]-b[2] > .02: S.shoot(f'prop_{k}_dead_{n}_d', NODES[n], 10240, 32, b)
    print('PROPS DONE', flush=True); sys.exit()

who = sys.argv[3]; ALLN = ('mezz', 'foot', 'bench', 'edge', 'phone', 'water'); LAND = ALLN[:5]
H = lambda at, yaw, **k: (lambda pose, head=0., look=0., **q: heron(at, yaw, pose, head, look, **{**k, **q}))
def with_case(f, at, yaw):
    def g(*a, **k): f(*a, **k); briefcase(at, yaw, 1.15)
    return g
c_ = with_case(H((4.70, 40.6, .004), 2.75, k=1.08, blue=1.35), (4.86, 40.05, .004), 1.2); h_ = H((-4.95, 41.2, .004), -.30, k=1.45, hat=True, seed=5, blue=1.9); f_ = H((2.25, 38.55, W-.23), -1.75, k=1.08, seed=6); r_ = H((.93, -4.05, .455), .55, k=.93, seed=1, blue=1.3)
def queue(*hs): [songbird('whitethroat', (6.06+.25*i, 32.56+[0, .03, -.02, .02][i], .003), math.pi+[.12, -.1, .05, -.15][i], 1.45, h, l, bag=True, seed=20+i) for i, (h, l) in enumerate(hs)]
def bird(kind, at, yaw, seed, k=1.35):
    """how every songbird moves: ahead, left, right, at you-ish, down, singing, singing louder, turned round"""
    return [lambda q=q: songbird(kind, at, yaw, k, seed=seed, **q) for q in (dict(), dict(head=.85, look=.1), dict(head=-.9, look=.05), dict(head=.35, look=.25), dict(head=-.3, look=-.55), dict(head=.15, sing=True), dict(head=-.1, look=.18, sing=True), dict(turn=2.5, head=-.6))]
RAILZ = 5.24+.030      # top of the mezzanine handrail
def sitting(kind, at, yaw, seed, spots, wd, k=1.35, room=1.): return (wd, spots, (), (at[0], at[1], at[2]+.085*k), .125*k*room*max(1., KIND[kind]['k']), bird(kind, at, yaw, seed, k), False)
_s = Matrix.Translation((SWAN[0], SWAN[1], W)) @ Matrix.Rotation(math.pi/2+SWAN[2], 4, 'Z'); HEAD_ = tuple(_s @ Vector((1.12, 0, 1.885)))
# world, spots, spots seen through the water, centre, radius, poses, station without the train?
CAST = {
    'commuter': ('live', ALLN, (), (4.64, 40.42, .70), .96, [lambda: c_('rest'), lambda: c_('rest', -1.0), lambda: c_('tall', -1.05), lambda: c_('rest', 1.6), lambda: c_('tall', 1.75), lambda: c_('rest', .5, -.75), lambda: c_('tall', .3, .5), lambda: c_('hunch', .1)], False),
    'hat': ('live', ALLN, LAND, (-4.95, 41.2, 1.0), 1.13, [lambda: h_('rest'), lambda: h_('rest', .9), lambda: h_('tall', .95), lambda: h_('rest', -.8), lambda: h_('hunch', -.1), lambda: h_('tall', -.2, -.35)], True),
    'fisher': ('dead', LAND, (), (2.25, 38.35, .20), .86, [lambda: f_('stalk'), lambda: f_('stalk', .45), lambda: f_('rest', .75), lambda: f_('strike'), lambda: f_('rest', .7, .1, card=True), lambda: f_('tall', -.3, .1, card=True), lambda: f_('tall', .8), lambda: f_('hunch', .2)], False),
    'queue': ('live', ('bench', 'edge', 'foot'), (), (6.44, 32.56, .10), .56, [lambda: queue((0, 0), (.1, 0), (-.1, 0), (0, 0)), lambda: queue((-.9, 0), (-.8, 0), (-.9, .1), (-.7, 0)), lambda: queue((1.25, .3), (1.2, .35), (1.3, .3), (1.25, .35)), lambda: queue((.2, -.4), (-.6, 0), (.1, 0), (1.2, .3)), lambda: queue((-.1, 0), (.1, 0), (1.25, .35), (0, -.5)), lambda: queue((-.4, .5), (-.3, .55), (-.4, .5), (-.35, .6))], False),
    'rider': ('ride', ('ride',), (), (.95, -4.0, 1.08), .80, [lambda: r_('rest', -.5), lambda: r_('rest', .3), lambda: r_('rest', 1.05), lambda: r_('rest', 1.05, -.2), lambda: r_('hunch', .2), lambda: r_('hunch', 1.0)], False),
    # songbirds. three on the railing where you come in, one on the swan, the rest in the tree
    'cardinal': sitting('cardinal', (3.28, 6.62, RAILZ), -2.2, 31, ('mezz',), 'dead'), 'goldfinch': sitting('goldfinch', (3.28, 7.10, RAILZ), 2.5, 32, ('mezz',), 'dead'), 'jay': sitting('bluejay', (2.50, 4.89, RAILZ), 1.3, 33, ('mezz',), 'live', 1.35, 1.1),
    'robin': sitting('robin', (3.28, 6.85, RAILZ), -2.6, 34, ('mezz',), 'live'), 'swanbird': sitting('chickadee', HEAD_, -.6, 35, ('mezz', 'foot', 'bench'), 'dead', 1.7),
    'tree1': 'cardinal', 'tree2': 'goldfinch', 'tree3': 'bluejay', 'tree4': 'chickadee'}
def film():
    r = bpy.context.scene.render; r.film_transparent = True; r.use_border = r.use_crop_to_border = False
def aim(p, c, rad):
    """a square picture of whatever is at c: camera matrix, field of view, and where the picture's corners are in the station"""
    p, c = Vector(p), Vector(c); d = c-p; q = d.to_track_quat('-Z', 'Y').to_matrix(); fov = 2*math.asin(min(.9, rad/d.length)); h = d.length*math.tan(fov/2); x, y = q.col[0], q.col[1]
    return q, fov, [[round(v, 4) for v in c+x*a*h+y*b*h] for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))], d.length
def snap(p, q, fov, px, path, spp, ev):
    """like render(), but looking anywhere"""
    s = bpy.context.scene; c = s.cycles; s.render.engine = 'CYCLES'; c.samples = spp; c.use_adaptive_sampling = False; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'; c.denoising_prefilter = 'ACCURATE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.max_bounces = 6; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 3; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.use_light_tree = True; s.render.use_persistent_data = True
    cam = s.camera
    if cam is None: cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); bpy.context.collection.objects.link(cam); s.camera = cam
    cam.data.type = 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = fov; cam.data.clip_start = .02; cam.data.clip_end = 3000; cam.location = p; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q.to_quaternion(); r = s.render; r.resolution_x = r.resolution_y = px; r.resolution_percentage = 100; r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.color_mode = 'RGBA'; f = f'/tmp/s_{os.getpid()}.exr'; r.filepath = f; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f, check_existing=False); a = np.empty(px*px*4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(px, px, 4)[::-1].astype(np.float16)
META = f'{out}/tiles_{who}.json'; meta = json.load(open(META)) if os.path.exists(META) else {}
def surface():   # what's under the water stays under the water
    o = mesh('surface', [(-4.3, Y0, W), (4.3, Y0, W), (4.3, Y1, W), (-4.3, Y1, W)], [(0, 1, 2, 3)], 'black'); o.is_holdout = True
    for a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(o, a, False)
t0 = time.time()
if who in CAST:
    wd, spots, under, C, rad, poses, notrain = CAST[who] if who[:4] != 'tree' else ('dead', (), (), None, 0, [], False)
    if notrain: import station; station.car = lambda *a, **k: None
    build(wd); lights(wd); extra_mats(); mats(); film(); old = list(bpy.data.objects)
    for o in old:
        if o.type in ('MESH', 'FONT', 'CURVE'): o.is_holdout = True
    if wd == 'dead': surface()
    if who[:4] == 'tree':   # a twig facing the platform, away from the sparrows that already live there
        import station; i = int(who[4])-1; c = sorted((p for p in station.TWIGS if p.x > -1.2 and 1.0 < p.z < 3.4 and p.y < 43.2), key=lambda p: -p.x); got = []
        for p in c:
            if all((p-q).length > .6 for q in got) and all((p-Vector(q)).length > .4 for q in ((.41, 41.27, 2.33), (.45, 42.58, 2.52), (.25, 41.67, 2.28))): got.append(p)
        p = got[i]; print('twig', who, tuple(round(v, 2) for v in p), len(got), flush=True); wd, spots, under, C, rad, poses, notrain = sitting(CAST[who], (p.x, p.y, p.z+.010), [-.9, -1.9, .3, -1.2][i], 40+i, ('foot', 'bench', 'edge'), 'dead', 1.6)
    if who in ('jay', 'robin'):   # the railing is lit from behind and a bluejay turns into a crow. a little fill from over your shoulder
        c = Vector(C); e = Vector(NODES['mezz'])+Vector((-.25, -.2, .45)); d = (c-e).length; L = bpy.data.lights.new('fill', 'AREA'); L.size = .5; L.color = (.92, .96, 1); L.energy = 2.2*d*d*(.75 if who == 'jay' else .3)
        o = bpy.data.objects.new('fill', L); o.location = e; o.rotation_euler = (c-e).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o)
    todo = [(n, 0) for n in spots]+[(n, 1) for n in under]; strips = {}; empty = {}
    for i, pose in enumerate([lambda: None]+poses):
        b = set(bpy.data.objects); pose(); new = [o for o in bpy.data.objects if o not in b]
        for n, m in todo:
            nm = f'{wd}_{who}_{n}'+('_m' if m else '')
            if nm in meta: continue
            x, y, z = NODES[n]; p = (x, y, 2*W-z if m else z); q, fov, corners, dist = aim(p, C, rad); px = int(min(640, max(48, fov*(1000 if m else 1750))))//(4 if PV else 1)//8*8+8
            for o in old:   # some things are only there if you're standing above the water
                if o.type in ('MESH', 'FONT', 'CURVE'): o.visible_camera = not (m and o.get('below'))
            a = snap(p, q, fov, px, nm, 16 if PV else 40, EV[wd])
            if i == 0: empty[nm] = a[..., 3:].astype(np.float32); continue
            e = empty[nm]; al = np.clip((a[..., 3:].astype(np.float32)-e)/np.maximum(1-e, .05), 0, 1); a = np.concatenate([a[..., :3]*np.where(a[..., 3:] > .01, al/np.maximum(a[..., 3:], .01), 0), al], -1).astype(np.float16); strips.setdefault(nm, []).append(a)
            if len(strips[nm]) == len(poses): np.save(f'{out}/{nm}.npy', np.concatenate(strips.pop(nm), 1)); meta[nm] = dict(c=corners, n=len(poses)); json.dump(meta, open(META, 'w')); print('DONE', nm, px, round(time.time()-t0), 's', flush=True)
        for o in new: bpy.data.objects.remove(o)
else:   # the ones that swim: seen from every side and three heights, then drawn wherever they are
    build('dead'); lights('dead'); mats(); film(); at = Vector((2.3, 35.4, W))
    for o in bpy.data.objects:
        if o.type in ('MESH', 'FONT', 'CURVE'): o.visible_camera = False   # lights them, but can't stand in front of them (the ramp did)
    surface(); b = set(bpy.data.objects); (duck((0, 0, 0), 0) if who == 'duck' else duckling((0, 0, 0), 0)); hub = bpy.data.objects.new('hub', None); bpy.context.collection.objects.link(hub)
    for o in bpy.data.objects:
        if o not in b and o is not hub: o.parent = hub
    rad, up, px = (.30, .125, 208) if who == 'duck' else (.105, .046, 144); YAW, EL = (8, (.10,)) if PV else (32, (.10, .32, .75)); rows = []; hub.location = at
    old = f'{out}/dead_{who}_all.npy'; old = np.load(old) if os.environ.get('ROWS') and os.path.exists(old) else None   # ROWS=0 redoes only the lowest
    for ei, e in enumerate(EL):
        if old is not None and str(ei) not in os.environ['ROWS']: h = old.shape[0]//len(EL); rows.append(old[ei*h:(ei+1)*h]); continue
        row = []
        for i in range(YAW): hub.rotation_euler = (0, 0, 2*math.pi*i/YAW); d = 5.; c = at+Vector((0, 0, up)); p = c+Vector((math.cos(e)*d*.55, -math.cos(e)*d*.835, math.sin(e)*d)); q, fov, _, _ = aim(p, c, rad); row.append(snap(p, q, fov, px, '', 32, .6))
        k = 16 if not PV else 8; rows += [np.concatenate(row[j:j+k], 1) for j in range(0, YAW, k)]; print(who, e, round(time.time()-t0), 's', flush=True)
    np.save(f'{out}/dead_{who}_all.npy', np.concatenate(rows, 0)); meta[f'dead_{who}_all'] = dict(yaw=YAW, el=EL, rad=rad, up=up, az=round(math.atan2(-.835, .55), 5)); json.dump(meta, open(META, 'w'))
print('TILES DONE', who, round(time.time()-t0), 's', flush=True)
