import sys, os, time, json
from station import *
# name: (x, y, eye z)
NODES = {'mezz': (1.6, 4.42, 5.95), 'foot': (6.1, 15.2, 1.65), 'bench': (5.9, 28.6, 1.62), 'edge': (4.75, 36.6, 1.6), 'phone': (6.2, 57.0, 1.62), 'water': (1.7, 33.0, 1.25), 'ride': (-.25, -1.6, 1.42)}
def lights(world):
    s = bpy.context.scene; w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background'] if 'Background' in t.nodes else None
    if bg is None: t.nodes.clear(); bg = t.nodes.new('ShaderNodeBackground'); o = t.nodes.new('ShaderNodeOutputWorld'); t.links.new(bg.outputs[0], o.inputs[0])
    def area(loc, rot, sx, sy, col, power, spread=math.pi):
        l = bpy.data.lights.new('a', 'AREA'); l.shape = 'RECTANGLE'; l.size = sx; l.size_y = sy; l.color = col; l.energy = power; l.spread = spread; o = bpy.data.objects.new('a', l); o.location = loc; o.rotation_euler = rot; bpy.context.collection.objects.link(o); o.visible_camera = False; o['below'] = False; return o
    if world == 'dead':
        bg.inputs[0].default_value = (.30, .55, .72, 1); bg.inputs[1].default_value = 1.6
        l = bpy.data.lights.new('sun', 'SUN'); l.energy = 60; l.angle = .02; l.color = (.80, .95, 1.); o = bpy.data.objects.new('sun', l); o.rotation_euler = (-.10, .13, 0); bpy.context.collection.objects.link(o); o['below'] = False
        area((HOLE[0], HOLE[1], 12), (0, 0, 0), 4.5, 5.5, (.55, .82, 1.), 9000)
        # the other station, shining up through the water
        area((0, 20, W-.02), (math.pi, 0, 0), 8.4, 50, (1., .56, .24), 1100); area((0, 60, W-.02), (math.pi, 0, 0), 8.4, 26, (.55, .7, 1.), 900)
        for y in (8, 26, 58): area((0, y, 7.6), (0, 0, 0), 6, 14, (.28, .62, .70), 170)
        area((8.35, 60, 2.9), (0, .5, 0), .3, .3, (1., .42, .12), 60)
    else:
        n = t.nodes; bg.inputs[1].default_value = .34; geo = n.new('ShaderNodeNewGeometry'); 
        # night sky: gradient, stars, one very large moon sitting on the sea
        inc = n.new('ShaderNodeVectorMath'); inc.operation = 'SCALE'; inc.inputs[3].default_value = -1; t.links.new(geo.outputs['Incoming'], inc.inputs[0]); d = inc.outputs[0]
        sep = n.new('ShaderNodeSeparateXYZ'); t.links.new(d, sep.inputs[0]); cr = n.new('ShaderNodeValToRGB'); t.links.new(sep.outputs[2], cr.inputs[0]); e = cr.color_ramp.elements
        e[0].position = 0; e[0].color = (.10, .16, .30, 1); e[1].position = .7; e[1].color = (.004, .008, .03, 1); k = e.new(.16); k.color = (.022, .045, .13, 1)
        vo = n.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 130; t.links.new(d, vo.inputs['Vector']); mr = n.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .085; mr.inputs[2].default_value = .02; mr.inputs[3].default_value = 0; mr.inputs[4].default_value = 2.2; t.links.new(vo.outputs['Distance'], mr.inputs[0])
        ad = n.new('ShaderNodeMix'); ad.data_type = 'RGBA'; ad.blend_type = 'ADD'; ad.inputs[0].default_value = 1; t.links.new(cr.outputs[0], ad.inputs[6]); t.links.new(mr.outputs[0], ad.inputs[7]); t.links.new(ad.outputs[2], bg.inputs[0])
        m = N('moon'); p = m.noise(.2, 8, .62); pp = m.noise(.07, 3, .5); c = m.mix(m.ramp(pp, .42, .60), (1., .93, .80), (.56, .52, .47)); c = m.mix(m.ramp(p, .45, .75, 0, .5), c, (.40, .37, .34)); em = m.n('Emission', Color=c, Strength=.40); m.t.links.new(em.outputs[0], m.out.inputs[0])
        bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=12.5 if world == 'live' else 16, location=(-3.5, 204, 8.6) if world == 'live' else (193, -83, 9.5)); o = bpy.context.object; o.data.materials.append(MATS['moon']); o['below'] = False
        if world == 'ride': area((14, 3, 4.5), (0, math.pi/2-.3, 0), 6, 24, (.42, .60, 1.), 1500); return
        area((0, Y1+14, 6), (math.pi/2, 0, math.pi), 18, 12, (.45, .62, 1.), 900)
        for y in (12, 28, 44, 60): area((5.2, y, 7.2), (0, -.55, 0), 2.5, 13, (1., .80, .58), 420)
        for y in range(8, 72, 8): area((1.5, y, W-.02), (math.pi, 0, 0), 4.5, 6, (.75, .72, .62), 5)

def tonemap(a, ev):
    """exposure, a filmic shoulder with a gentle toe, and highlights that go warm-white instead of neon"""
    a = np.maximum(a[..., :3], 0)*2**ev; l = a.max(-1, keepdims=True); w = np.clip((l-1)/(l+5), 0, 1)**1.2; a = a*(1-w)+l*w
    x = a*.75; y = (x*(2.51*x+.03))/(x*(2.43*x+.59)+.14); y = np.clip(y, 0, 1); return np.where(y <= .0031308, y*12.92, 1.055*y**(1/2.4)-.055)

def render(pos, path, width, spp, mirror=False, persp=None, ev=0., alpha=False):
    s = bpy.context.scene; s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = spp; c.use_adaptive_sampling = spp > 16; c.adaptive_threshold = .03; c.denoising_prefilter = 'ACCURATE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 7; c.diffuse_bounces = 4; c.glossy_bounces = 3; c.transmission_bounces = 3; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 4; c.use_light_tree = True; s.render.use_persistent_data = True
    cam = s.camera
    if cam is None: cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); bpy.context.collection.objects.link(cam); s.camera = cam; cam['below'] = False
    x, y, z = pos; cam.location = (x, y, 2*W-z if mirror else z); cd = cam.data; cd.clip_start = .02; cd.clip_end = 3000
    for o in bpy.data.objects:
        if o.type in ('MESH', 'FONT', 'CURVE'): o.visible_camera = not ((mirror and o.get('below')) or o.get('envhide'))
    if persp: cd.type = 'PERSP'; cd.angle = persp[2]; cam.rotation_euler = (math.pi/2+persp[1], 0, persp[0]); s.render.resolution_x = width; s.render.resolution_y = width*9//16
    else: cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'; cam.rotation_euler = (math.pi/2, 0, 0); s.render.resolution_x = width; s.render.resolution_y = width//2
    s.render.resolution_percentage = 100; s.render.image_settings.file_format = 'OPEN_EXR'; s.render.image_settings.color_depth = '16'; s.render.image_settings.color_mode = 'RGBA' if alpha else 'RGB'; s.render.filepath = '/tmp/r.exr'
    t = time.time(); bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load('/tmp/r.exr', check_existing=False); im.colorspace_settings.name = [i.identifier for i in im.colorspace_settings.bl_rna.properties['name'].enum_items if 'Non' in i.identifier or 'Raw' in i.identifier or i.identifier == 'NONE'][0] if False else im.colorspace_settings.name
    h, wd = im.size[1], im.size[0]; a = np.empty(h*wd*4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, wd, 4)[::-1]; bpy.data.images.remove(im)
    np.save(path+'.npy', a[..., :4 if alpha else 3].astype(np.float16)); from PIL import Image; Image.fromarray((tonemap(a, ev)*255+.5).astype(np.uint8)).save(path+'.png'); print('DONE', path, round(time.time()-t, 1), 's', flush=True)

class Shots:
    """pieces of a 360: rendered as a crop, with where it goes written down next to it (r = left, top, right, bottom of the full 360, 0-1)"""
    def __init__(self, out, name, ev, q=1): self.out, self.f, self.ev, self.q = out, f'{out}/{name}.json', ev, q; self.d = json.load(open(self.f)) if os.path.exists(self.f) else {}
    def shoot(self, name, pos, width, spp, box, mirror=False, alpha=False):
        if name in self.d and os.path.exists(f'{self.out}/{name}.npy'): return
        width //= self.q; H = width//2; y0, y1, p0, p1 = box; X0, X1 = int((.5+y0/2/math.pi)*width), math.ceil((.5+y1/2/math.pi)*width); B, T = int((.5+p0/math.pi)*H), math.ceil((.5+p1/math.pi)*H); r = bpy.context.scene.render
        r.use_border = r.use_crop_to_border = True; r.border_min_x = (X0+.01)/width; r.border_max_x = (X1+.01)/width; r.border_min_y = (B+.01)/H; r.border_max_y = (T+.01)/H
        render(pos, f'{self.out}/{name}', width, spp, mirror=mirror, ev=self.ev, alpha=alpha); h, w = np.load(f'{self.out}/{name}.npy', mmap_mode='r').shape[:2]; assert (w, h) == (X1-X0, T-B), (name, w, h, X1-X0, T-B)
        self.d[name] = dict(p=[round(float(v), 3) for v in (pos[0], pos[1], 2*W-pos[2] if mirror else pos[2])], r=[X0/width, 1-T/H, X1/width, 1-B/H]); json.dump(self.d, open(self.f, 'w'), indent=1)
