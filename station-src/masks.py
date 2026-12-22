"""where is water actually visible from each spot? one cheap pass: everything black, water white."""
import sys; import station; from render import *
wd, out, width = sys.argv[1], sys.argv[2], int(sys.argv[3])
gone = len(sys.argv) > 4   # masks.py live <out> 4096 gone: after the train has left
if gone: station.car = lambda *a, **k: None
build(wd); s = bpy.context.scene; s.world = bpy.data.worlds.new('w'); s.world.use_nodes = True
for nd in s.world.node_tree.nodes:
    if nd.type == 'BACKGROUND': nd.inputs[1].default_value = 0
emit('M_black', (0, 0, 0), 0); emit('M_water', (1, 1, 1), 1)
for o in list(bpy.data.objects):
    if o.type not in ('MESH', 'CURVE', 'FONT'): continue
    ms = o.data.materials
    if len(ms) and ms[0].name.split('.')[0] in ('window', 'windshield', 'glass'): o.hide_render = True; continue
    ms.clear(); ms.append(MATS['M_black'])
z = W if wd != 'ride' else -1.15; h = 4.32
q = [[(-h, Y0, z), (h, Y0, z), (h, Y1, z), (-h, Y1, z)]] if wd != 'ride' else []
if wd != 'dead': y = Y1-2 if wd == 'live' else -2500; q.append([(-2500, y, z), (2500, y, z), (2500, 2500, z), (-2500, 2500, z)])
for c in q: mesh('water', c, [(0, 1, 2, 3)], 'M_water')
c = s.cycles; import render as R_
for n in (['ride'] if wd == 'ride' else ['mezz', 'edge', 'bench', 'foot', 'phone']+(['water'] if wd == 'live' else [])):
    p = f'{out}/{wd}_{n}_{"v" if gone else "w"}.png'
    if os.path.exists(p): continue
    s.render.engine = 'CYCLES'; c.samples = 12; c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 0; c.transparent_max_bounces = 2; s.render.use_persistent_data = True
    if s.camera is None: cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); bpy.context.collection.objects.link(cam); s.camera = cam; cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'; cd.clip_start = .02; cd.clip_end = 9000
    s.camera.location = NODES[n]; s.camera.rotation_euler = (math.pi/2, 0, 0); s.render.resolution_x = width; s.render.resolution_y = width//2; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.filepath = '/tmp/m%d.exr' % gone; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load('/tmp/m%d.exr' % gone, check_existing=False); a = np.empty(im.size[0]*im.size[1]*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)[::-1, :, 0]; bpy.data.images.remove(im)
    from PIL import Image; Image.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8)).save(p); print('MASK', p, flush=True)
