"""geometry + material helpers for the deep end. units: metres, z up, +y runs down the platform."""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix, noise
PROXY = []   # (verts, tris) of everything the browser needs to know the shape of
MATS = {}
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); PROXY.clear(); MATS.clear()

def _proxy(v, f):
    v = np.asarray(v, float); t = []
    for q in f:
        for i in range(1, len(q) - 1): t.append((q[0], q[i], q[i + 1]))
    PROXY.append((v, np.asarray(t, int)))

def mesh(name, v, f, mat, proxy=False, smooth=False, bevel=0, below=False, seg=2):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in v], [], [tuple(q) for q in f]); me.update()
    if bevel:
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, affect='EDGES', clamp_overlap=True)
        bm.to_mesh(me); bm.free()
    me.polygons.foreach_set('use_smooth', [bool(smooth)] * len(me.polygons)); me.update()
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(MATS[mat] if isinstance(mat, str) else mat)
    if proxy: _proxy(v, f)
    o['below'] = below
    return o

BF = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(x0, x1, y0, y1, z0, z1, mat, bevel=.008, proxy=True, below=False, M=None):
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    if M is not None: v = [tuple(M @ Vector(p)) for p in v]
    return mesh('box', v, BF, mat, proxy, bevel=min(bevel, .3*min(x1-x0, y1-y0, z1-z0)), below=below)

def tube(pts, r, mat, n=10, proxy=False, radii=None):
    pts = [Vector(p) for p in pts]; v = []; f = []; up = Vector((.13, .27, .95)).normalized()
    for i, p in enumerate(pts):
        d = (pts[min(i+1, len(pts)-1)] - pts[max(i-1, 0)]).normalized()
        a = d.cross(up).normalized(); b = d.cross(a); rr = radii[i] if radii else r
        for k in range(n):
            t = 2*math.pi*k/n; v.append(p + a*math.cos(t)*rr + b*math.sin(t)*rr)
    for i in range(len(pts)-1):
        for k in range(n): f.append((i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k))
    f += [tuple(range(n))[::-1], tuple((len(pts)-1)*n+k for k in range(n))]
    return mesh('tube', v, f, mat, proxy, smooth=True)

def lathe(prof, at, mat, n=32, proxy=False):
    v = []; f = []
    for r, z in prof:
        for k in range(n): t = 2*math.pi*k/n; v.append((at[0]+r*math.cos(t), at[1]+r*math.sin(t), at[2]+z))
    for i in range(len(prof)-1):
        for k in range(n): f.append((i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k))
    return mesh('lathe', v, f, mat, proxy, smooth=True)

def write_geo(parts, path):
    """the rough shape of the place, for the browser: welded, 16 bit, 300 units to the metre"""
    V, F, o = [], [], 0
    for v, f in parts: V.append(v); F.append(np.asarray(f)+o); o += len(v)
    V = np.concatenate(V); F = np.concatenate(F); q = np.round(V*300).astype(np.int64); assert abs(q).max() < 32768, 'geometry past 109 m does not fit in 16 bits'; u, inv = np.unique(q, axis=0, return_inverse=True); F = inv.reshape(-1)[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    with open(path, 'wb') as fh: np.array([len(u), len(F)], np.uint32).tofile(fh); u.astype(np.int16).tofile(fh); (b'' if len(u) % 2 == 0 else fh.write(b'\0\0')); F.astype(np.uint32).tofile(fh)
    print(path, len(u), len(F), flush=True)

FONT = None
def text(s, at, size, rot, mat, align='LEFT', depth=.004, vertical=False):
    global FONT
    if FONT is None or FONT.name not in bpy.data.fonts: FONT = bpy.data.fonts.load('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf')
    c = bpy.data.curves.new('t', 'FONT'); c.body = s; c.size = size; c.font = FONT; c.extrude = depth; c.align_x = align; c.align_y = 'CENTER'
    o = bpy.data.objects.new('t', c); bpy.context.collection.objects.link(o); o.location = at; o.rotation_euler = rot; c.materials.append(MATS[mat]); o['below'] = False
    return o

def fast(name, v, quads, mat):
    """big all-quad meshes without from_pydata"""
    me = bpy.data.meshes.new(name); n = len(quads); k = quads.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.astype(np.float32).ravel())
    me.loops.add(n*k); me.loops.foreach_set('vertex_index', quads.astype(np.int32).ravel())
    me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n*k, k, dtype=np.int32))
    me.polygons.foreach_set('use_smooth', np.zeros(n, bool)); me.update(calc_edges=True); me.materials.append(MATS[mat])
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o['below'] = False; return o

# ---------------------------------------------------------------- materials
class N:
    """tiny node-graph sugar"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); MATS[name] = s.m
        s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
        s.geo = s.t.nodes.new('ShaderNodeNewGeometry')
    def n(s, kind, **inp):
        nd = s.t.nodes.new('ShaderNode' + kind)
        for k, v in inp.items():
            if k.startswith('_'): setattr(nd, k[1:], v); continue
            sock = nd.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else nd.inputs[k.replace('_', ' ')]
            s.put(sock, v)
        return nd
    def put(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], sock)
        else:
            if sock.type == 'RGBA' and len(v) == 3: v = (*v, 1)
            sock.default_value = v
    def math(s, op, a, b=0., c=0.): return s.n('Math', _operation=op, i0=a, i1=b, i2=c).outputs[0]
    def noise(s, scale, detail=6, rough=.6, stretch=None, dist=0.):
        p = s.geo.outputs['Position']
        if stretch: p = s.n('VectorMath', _operation='MULTIPLY', i0=p, i1=stretch).outputs[0]
        return s.n('TexNoise', Vector=p, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist).outputs[0]
    def ramp(s, f, a, b, lo=0., hi=1.): return s.n('MapRange', Value=f, From_Min=a, From_Max=b, To_Min=lo, To_Max=hi, _interpolation_type='SMOOTHSTEP').outputs[0]
    def mix(s, f, a, b):
        nd = s.t.nodes.new('ShaderNodeMix'); nd.data_type = 'RGBA'
        s.put(nd.inputs[0], f); s.put(nd.inputs[6], a); s.put(nd.inputs[7], b); return nd.outputs[2]
    def mul(s, a, b):
        nd = s.t.nodes.new('ShaderNodeMix'); nd.data_type = 'RGBA'; nd.blend_type = 'MULTIPLY'; nd.inputs[0].default_value = 1
        s.put(nd.inputs[6], a); s.put(nd.inputs[7], b); return nd.outputs[2]
    def bump(s, h, strength=.3, dist=.01): return s.n('Bump', Height=h, Strength=strength, Distance=dist).outputs[0]
    def bsdf(s, **kw):
        b = s.n('BsdfPrincipled', **kw); s.t.links.new(b.outputs[0], s.out.inputs[0]); return s.m

def emit(name, col, k):
    n = N(name); e = n.n('Emission', Color=col, Strength=k); n.t.links.new(e.outputs[0], n.out.inputs[0]); return n.m
def plain(name, col, rough=.5, metal=0., bumpy=0., **kw):
    n = N(name); args = dict(Base_Color=col, Roughness=rough, Metallic=metal, **kw)
    if bumpy: args['Normal'] = n.bump(n.noise(60), bumpy, .004)
    return n.bsdf(**args)

def materials(dead):
    D = dead
    def z_of(n): return n.n('SeparateXYZ', Vector=n.geo.outputs['Position']).outputs[2]
    # raw concrete: board marks, water stains running down, moss where it stays wet
    for nm, base in (('concrete', (.60,.545,.47)), ('concrete2', (.50,.46,.41))):
        n = N(nm); big = n.noise(.55, 5); fine = n.noise(14, 8, .7); pores = n.noise(70, 3)
        streak = n.noise(1.5, 5, .6, (2.2, 2.2, .16))
        c = n.mix(n.ramp(big, .3, .75), tuple(x*.82 for x in base), tuple(min(1, x*1.08) for x in base))
        c = n.mix(n.ramp(fine, .45, .8, 0, .35), c, tuple(x*.55 for x in base))
        if D:
            c = n.mul(c, (.62,.70,.70))
            c = n.mix(n.ramp(streak, .47, .68, 0, .85), c, (.055,.06,.055))
            c = n.mix(n.ramp(n.noise(.9, 7, .65), .56, .72, 0, .8), c, (.05,.085,.03))
            low = n.math('MULTIPLY', n.ramp(z_of(n), 1.3, -.1), n.ramp(n.noise(3, 6), .35, .6))
            c = n.mix(low, c, (.03,.05,.025))
            r = n.ramp(streak, .4, .7, .85, .32)
        else: r = n.ramp(fine, .3, .8, .62, .85)
        h = n.math('ADD', n.math('MULTIPLY', fine, .6), n.ramp(pores, .62, .72, 0, -.5))
        n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(h, .45, .02))
    # the red hex quarry tile
    n = N('tile'); isl = n.geo.outputs['Random Per Island']; cr = n.n('ValToRGB', Fac=isl)
    el = cr.color_ramp.elements; el[0].color = (.17,.045,.030,1); el[1].color = (.33,.105,.062,1); e = el.new(.5); e.color = (.24,.066,.042,1)
    c = n.mix(n.ramp(n.noise(40, 4), .4, .8, 0, .3), cr.outputs[0], (.10,.035,.025)); wet = n.noise(.55, 4, .55)
    if D:
        c = n.mix(n.ramp(n.noise(1.6, 7, .7), .46, .64, 0, .9), c, (.045,.055,.028)); c = n.mul(c, (.75,.8,.8))
        r = n.ramp(wet, .42, .56, .04, .6)
    else: r = n.math('ADD', n.ramp(wet, .3, .7, .10, .22), n.math('MULTIPLY', isl, .06))
    n.bsdf(Base_Color=c, Roughness=r, Normal=n.bump(n.noise(22, 5), .12 if not D else .3, .004), Coat_Weight=.0 if D else .25, Coat_Roughness=.08)
    plain('grout', (.05,.035,.03) if D else (.12,.085,.07), .5 if D else .7)
    n = N('granite'); s1 = n.noise(190, 2, .5); s2 = n.noise(85, 3, .6)
    c = n.mix(n.ramp(s1, .42, .6), (.20,.19,.185), (.60,.585,.56)); c = n.mix(n.ramp(s2, .55, .65), c, (.055,.05,.05))
    if D: c = n.mix(n.ramp(n.noise(2, 7, .7), .45, .62, 0, .85), n.mul(c, (.6,.66,.64)), (.035,.05,.02))
    n.bsdf(Base_Color=c, Roughness=.35 if D else .22)
    n = N('bronze'); g = n.noise(3, 6); c = n.mix(n.ramp(g, .3, .7), (.075,.045,.028), (.13,.082,.052))
    if D: c = n.mix(n.ramp(n.noise(5, 8, .7), .5, .64, 0, .9), c, (.17,.075,.03))
    n.bsdf(Base_Color=c, Roughness=n.ramp(g, .3, .7, .28, .45) if not D else .55, Metallic=.75 if not D else .35)
    n = N('steel'); br = n.noise(120, 3, .6, (1, .012, 1)); c = (.56,.565,.57)
    if D: c = n.mix(n.ramp(n.noise(4, 8, .7), .5, .66), (.26,.27,.27), (.16,.07,.03))
    n.bsdf(Base_Color=c, Roughness=n.ramp(br, .3, .7, .26, .33) if not D else .5, Metallic=1. if not D else .7)
    plain('black', (.012,.012,.013), .35); plain('rubber', (.01,.01,.01), .5, bumpy=.2)
    plain('white', (.80,.78,.73) if not D else (.33,.36,.33), .45)
    plain('orange', (.62,.16,.035), .55, bumpy=.25); plain('brown', (.13,.055,.03), .6, bumpy=.25); plain('cream', (.72,.64,.50), .4)
    plain('red', (.50,.012,.015), .4); plain('navy', (.02,.05,.13), .35); plain('leather', (.12,.045,.02), .42, bumpy=.4); plain('brass', (.7,.46,.16), .25, 1.)
    n = N('carpet'); rib = n.noise(170, 1, .5, (1, .02, 1)); n.bsdf(Base_Color=n.mix(n.ramp(n.math('ADD', n.math('MULTIPLY', rib, .6), n.math('MULTIPLY', n.noise(150, 3), .4)), .38, .62), (.13,.045,.045), (.27,.105,.10)), Roughness=.95, Normal=n.bump(rib, .5, .006))
    plain('glass', (.9,.96,.95), .02, Transmission_Weight=1., IOR=1.05)
    n = N('alu'); br = n.noise(150, 3, .6, (1, .010, 1)); n.bsdf(Base_Color=(.66,.655,.64), Roughness=n.ramp(br, .3, .7, .30, .40), Metallic=.92, Normal=n.bump(br, .02, .002))
    plain('chrome', (.80,.80,.79), .10, 1.); n = N('band'); n.bsdf(Base_Color=(.150,.074,.050), Roughness=.36, Coat_Weight=.3, Coat_Roughness=.15); plain('seam', (.10,.10,.10), .6); plain('tactile', (.075,.042,.032) if not D else (.035,.032,.026), .55)
    plain('shell', (.70,.62,.44), .38, bumpy=.05); plain('vorange', (.72,.155,.022), .42, bumpy=.22); plain('vmustard', (.66,.32,.035), .42, bumpy=.22); plain('pedestal', (.36,.085,.02), .6)
    plain('greyroof', (.30,.30,.29), .6); plain('ink', (.015,.014,.013), .5); plain('coupler', (.75,.12,.02), .5); plain('linesign', (.02,.16,.42), .4)
    n = N('grain'); w_ = n.noise(9, 7, .7, (6, 6, .5)); n.bsdf(Base_Color=n.mix(n.ramp(w_, .35, .7), (.66,.60,.46), (.56,.50,.37)), Roughness=.45)
    plain('ceiling', (.62,.55,.42), .5)
    for nm, tint, k in (('window', (.80,.80,.76), 1.5), ('windshield', (.34,.33,.31), 1.6)):
        n = N(nm); fr = n.n('Fresnel', IOR=k); mx = n.n('MixShader', i0=n.math('MULTIPLY', fr.outputs[0], n.math('SUBTRACT', 1., n.geo.outputs['Backfacing'])), i1=n.n('BsdfTransparent', Color=tint), i2=n.n('BsdfGlossy', Roughness=.03)); n.t.links.new(mx.outputs[0], n.out.inputs[0])
    n = N('rock'); c = n.mix(n.ramp(n.noise(5, 8, .7), .4, .65), (.16,.15,.135), (.35,.33,.29)); c = n.mix(n.ramp(n.noise(1.7, 7, .7), .44, .58), c, (.045,.075,.022)); n.bsdf(Base_Color=c, Roughness=.7, Normal=n.bump(n.noise(11, 8, .7), .8, .05))
    n = N('earth'); n.bsdf(Base_Color=n.mix(n.ramp(n.noise(3, 8, .7), .4, .65), (.035,.024,.016), (.09,.065,.04)), Roughness=.9, Normal=n.bump(n.noise(7, 9, .7), 1., .1))
    n = N('bark'); n.bsdf(Base_Color=n.mix(n.noise(14, 6, .7, (1, 1, .25)), (.030,.020,.018), (.13,.092,.08)), Roughness=.8, Normal=n.bump(n.noise(25, 6, .7, (1, 1, .3)), .9, .02))
    for nm, a, b in (('petal', (.78,.38,.50), (.95,.80,.84)), ('leaf', (.035,.085,.015), (.10,.17,.03))):
        n = N(nm); col = n.mix(n.geo.outputs['Random Per Island'], a, b); d = n.n('BsdfDiffuse', Color=col); t = n.n('BsdfTranslucent', Color=col); mx = n.n('MixShader', i0=.45, i1=d, i2=t); n.t.links.new(mx.outputs[0], n.out.inputs[0])
    n = N('bed'); n.bsdf(Base_Color=n.mix(n.noise(2, 8, .7), (.03,.05,.045), (.11,.14,.11)), Roughness=.9, Normal=n.bump(n.noise(9, 8, .7), .8, .05))
    n = N('map'); p = n.geo.outputs['Position']; n.bsdf(Base_Color=(.75,.72,.64) if not D else (.3,.32,.27), Roughness=.3)
    for nm, c in (('l_red',(.52,.004,.045)),('l_orange',(.85,.26,.0)),('l_blue',(.0,.33,.72)),('l_green',(.0,.44,.05)),('l_yellow',(.95,.64,.0)),('l_silver',(.29,.34,.34))): plain(nm, c if not D else tuple(x*.35+.02 for x in c), .4)
