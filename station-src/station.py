"""one metro station, twice. world 'dead': closed, flooded, a hole in the roof and a cherry tree growing out of the rubble.
world 'live': the same place in the water's reflection, still open, train waiting, the far tunnel opening on a night sea."""
from lib import *
from lib import _proxy
R, CZ, W = 9.7, -.9, -.45           # vault radius, centre height, water level
PE, PW = 4.3, 8.7                   # platform edge, back wall
Y0, Y1 = -6., 74.                   # station length
HOLE = (0.6, 42.)
def arc(th, r): return (r*math.cos(th), CZ + r*math.sin(th))

def vault(dead):
    rnd = random.Random(4); n, L = 16, 2.42; t0 = math.asin((.35-CZ)/R); t1 = math.pi-t0; v = []; f = []; mats = 'concrete'
    def quad(a, b, c, d): i = len(v); v.extend((a, b, c, d)); f.append((i, i+1, i+2, i+3))
    def P(t, y, r): x, z = arc(t, r); return (x, y, z)
    rows = int((Y1-Y0)/L)+1
    for i in range(n):
        ta, tb = t0+(t1-t0)*i/n, t0+(t1-t0)*(i+1)/n; dt = tb-ta
        for j in range(rows):
            ya = Y0+j*L; yb = ya+L; x, z = arc((ta+tb)/2, R)
            if dead:
                d = math.hypot((x-HOLE[0])/3.0, ((ya+yb)/2-HOLE[1])/3.5) + rnd.uniform(-.14, .14)
                if d < 1 and z > 4: continue
            loops = []
            for ins, dep in ((0, 0), (.085, 0), (.10, .04), (.20, .40), (.235, .42), (.245, .47)):
                a, b, c, d = ta+dt*ins, tb-dt*ins, ya+L*ins, yb-L*ins; loops.append([P(a, c, R+dep), P(b, c, R+dep), P(b, d, R+dep), P(a, d, R+dep)])
            for p, q in zip(loops, loops[1:]):
                for k in range(4): quad(p[k], p[(k+1)%4], q[(k+1)%4], q[k])
            quad(*loops[-1])
    mesh('vault', v, f, mats, proxy=True)
    # light-tight shell behind it
    v = []; f = []; m = 40
    for y in (Y0-.1, Y1+.1):
        for k in range(m+1): t = -.2+(math.pi+.4)*k/m; x, z = arc(t, R+.75); v.append((x, y, z))
    for k in range(m):
        x, z = arc(-.2+(math.pi+.4)*(k+.5)/m, 1)
        if dead and abs(k+.5-m/2) < 6.5: continue
        f.append((k, k+1, m+2+k, m+1+k))
    mesh('shell', v, f, 'black')
    if dead:   # crown shell with the hole left open
        for ya, yb in ((Y0, HOLE[1]-4.4), (HOLE[1]+4.4, Y1)):
            v = []; f = []
            for y in (ya, yb):
                for k in range(16): t = math.pi/2-.62+1.24*k/15; x, z = arc(t, R+.75); v.append((x, y, z))
            mesh('crown', v, [(k, k+1, 17+k, 16+k) for k in range(15)], 'black')

def tiles(x0, x1, y0, y1, dead, seed):
    s = .105; w = s*math.sqrt(3); h = 1.5*s; rng = np.random.default_rng(seed)
    cx, cy = [], []
    for j in range(int((y1-y0)/h)+1):
        xs = np.arange(x0+w/2+(w/2 if j % 2 else 0), x1-w/2+1e-6, w); cx.append(xs); cy.append(np.full(len(xs), y0+s+j*h))
    cx = np.concatenate(cx); cy = np.concatenate(cy); m = len(cx)
    keep = np.ones(m, bool) if not dead else rng.random(m) > .035
    cx, cy = cx[keep], cy[keep]; m = len(cx); a = np.pi/6+np.arange(6)*np.pi/3
    amp = .0045 if dead else .0006; hz = rng.normal(0, amp, m); tx, ty = rng.normal(0, amp*4, (2, m))
    V = np.zeros((m, 18, 3))
    for r, (rad, z) in enumerate(((s-.004, -.03), (s-.004, -.0035), (s-.0085, 0.))):
        V[:, r*6:r*6+6, 0] = cx[:, None]+rad*np.cos(a); V[:, r*6:r*6+6, 1] = cy[:, None]+rad*np.sin(a)
        V[:, r*6:r*6+6, 2] = z+hz[:, None]+tx[:, None]*rad*np.cos(a)+ty[:, None]*rad*np.sin(a)
    q = [(r*6+k, r*6+(k+1) % 6, r*6+6+(k+1) % 6, r*6+6+k) for r in range(2) for k in range(6)]+[(12, 13, 14, 15), (12, 15, 16, 17)]
    q = np.array(q)[None]+np.arange(m)[:, None, None]*18
    fast('tiles', V.reshape(-1, 3), q.reshape(-1, 4), 'tile')

def platforms(dead):
    for s in (1, -1):
        a, b = sorted((s*PE, s*PW)); box(a, b, Y0, Y1-2, -.5, -.012, 'grout', 0)
        box(*sorted((s*PE, s*(PE+.1))), Y0, Y1-2, -3.2, -.5, 'concrete2', 0, below=True)
        ta, tb = sorted((s*(PE+1.24), s*PW)); tiles(ta, tb, Y0, Y1-2, dead, 3+s); tactile(s)
        # granite edge in slabs, with the lens lights
        y = Y0
        while y < Y1-2: box(*sorted((s*(PE-.07), s*(PE+.6))), y+.004, y+1.996, -.14, .004, 'granite', .012, proxy=False); y += 2
        for i in range(int((Y1-3-Y0)/1.0)):
            yy = Y0+.5+i; x = s*(PE+.27)
            lathe([(0, .012), (.07, .011), (.078, .006)], (x, yy, .002), 'lens' if not dead else ('lensdim' if (i*7+(s > 0)) % 13 == 0 else 'glassdead'), 20)
            lathe([(.078, .008), (.098, .008), (.10, .003)], (x, yy, .002), 'steel', 20)
        # parapet + trough + wall behind
        box(*sorted((s*PW, s*(PW+.22))), Y0, Y1, -.1, 1.02, 'concrete2', .02); box(*sorted((s*(PW-.03), s*(PW+.26))), Y0, Y1, 1.02, 1.07, 'granite', .008, proxy=False)
        box(*sorted((s*(PW+.22), s*9.95)), Y0, Y1, .1, .2, 'concrete2', 0, proxy=False)
        for i in range(int((Y1-Y0)/2.4)):
            y = Y0+.3+i*2.4
            if not dead: box(*sorted((s*(PW+.42), s*(PW+.52))), y, y+1.9, .62, .67, 'trough', 0, proxy=False)
        for i, y in enumerate((20, 36, 52, 66)): pylon(s*7.7, y, dead, i)
    box(-PE, PE, Y0, Y1, -3.3, -3.2, 'bed', 0, below=True)
    if dead:
        r = random.Random(8)
        for k in range(60): blob((r.uniform(-4, 4), r.uniform(Y0, Y1), -3.2), r.uniform(.15, .6), 'rock', k, below=True)

def tactile(s):
    box(*sorted((s*(PE+.605), s*(PE+1.225))), Y0, Y1-2, -.02, .0, 'tactile', .002, proxy=False)
    g = .062; xs = np.arange(PE+.645, PE+1.2, g); ys = np.arange(Y0+.05, Y1-2, g); X, Y = np.meshgrid(xs, ys); c = np.stack([s*X.ravel(), Y.ravel()], 1); m = len(c); a = np.arange(8)*np.pi/4
    V = np.zeros((m, 16, 3))
    for r_, (q, z) in enumerate(((.0125, 0), (.007, .0052))): V[:, r_*8:r_*8+8, 0] = c[:, :1]+q*np.cos(a); V[:, r_*8:r_*8+8, 1] = c[:, 1:]+q*np.sin(a); V[:, r_*8:r_*8+8, 2] = z
    q = np.array([(k, (k+1) % 8, 8+(k+1) % 8, 8+k) for k in range(8)]+[(8, 9, 10, 11), (8, 11, 12, 15), (12, 13, 14, 15)])[None]+np.arange(m)[:, None, None]*16
    fast('domes', V.reshape(-1, 3), q.reshape(-1, 4), 'tactile')

def pylon(x, y, dead, i):
    w = .21
    if dead and i == 1 and x > 0: M = Matrix.Translation((x-.35, y, 0)) @ Matrix.Rotation(-.13, 4, 'Y'); 
    else: M = Matrix.Translation((x, y, 0))
    box(-w, w, -w, w, 0, 2.75, 'bronze', .012, M=M)
    for rot in (0, math.pi, math.pi/2, -math.pi/2):      # the name runs sideways down the column, as it does on the real ones
        o = text('Haze', (0, 0, 0), .235, (0, 0, 0), 'white', 'LEFT')
        o.matrix_world = M @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Translation((0, -w-.003, 2.52)) @ Matrix.Rotation(math.pi/2, 4, 'X') @ Matrix.Rotation(-math.pi/2, 4, 'Z')
        for k, c in enumerate(('l_red', 'l_orange', 'l_blue', 'l_green', 'l_yellow', 'l_silver')):
            mesh('stripe', [tuple(M @ Matrix.Rotation(rot, 4, 'Z') @ Vector(p)) for p in ((-w+.02, -w-.002, .52-k*.055), (w-.02, -w-.002, .52-k*.055), (w-.02, -w-.002, .565-k*.055), (-w+.02, -w-.002, .565-k*.055))], [(0, 1, 2, 3)], c)

def blob(at, r, mat, seed, squash=.7, sub=3, below=False, proxy=False):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); off = Vector((seed*3.1, seed*1.7, seed*.9))
    for v in bm.verts:
        d = 1+.55*noise.noise(v.co*1.1+off)+.22*noise.noise(v.co*3+off)
        v.co = Vector((v.co.x*d*r, v.co.y*d*r, v.co.z*d*r*squash))+Vector(at)
    V = [tuple(v.co) for v in bm.verts]; F = [tuple(x.index for x in f.verts) for f in bm.faces]; bm.free(); return mesh('blob', V, F, mat, proxy, below=below, smooth=True)

def bench(x, y, dead):
    box(x-.27, x+.27, y-1.15, y+1.15, .36, .47, 'granite', .02); [box(x-.2, x+.2, yy-.16, yy+.16, 0, .36, 'concrete2', .02) for yy in (y-.75, y+.75)]

def mezzanine(dead):
    box(-9.3, 9.3, Y0, 5, 3.75, 4.12, 'concrete2', .02); tiles_z(4.16, dead)
    box(-9.0, 3.4, 4.78, 5.0, 4.1, 5.12, 'concrete', .025); box(7.45, 9.0, 4.78, 5.0, 4.1, 5.12, 'concrete', .025)
    tube([(-9, 4.89, 5.24), (3.28, 4.89, 5.24), (3.28, 7.95, 5.24), (5.62, 7.95, 5.24)], .032, 'brass' if not dead else 'bronze', 12)
    # a little lookout beside the escalator, for the system map to stand on
    box(3.18, 5.70, 4.9, 8.05, 3.75, 4.12, 'concrete2', .02); box(3.18, 3.38, 5.0, 8.05, 4.1, 4.30, 'concrete', .025); box(3.38, 5.70, 7.85, 8.05, 4.1, 4.30, 'concrete', .025); box(4.9, 5.3, 7.2, 7.6, 0, 3.76, 'concrete', .03)
    for y in np.arange(5.08, 8.0, .155): tube([(3.28, y, 4.28), (3.28, y, 5.24)], .0085, 'steel', 6)
    for x in np.arange(3.42, 5.66, .155): tube([(x, 7.95, 4.28), (x, 7.95, 5.24)], .0085, 'steel', 6)
    for x in np.arange(-8.5, 3.2, 1.4): tube([(x, 4.89, 5.1), (x, 4.89, 5.24)], .014, 'steel', 8)
    # back wall and the way you came: gates, a grille pulled down
    box(-10.5, 10.5, Y0-.3, Y0, -3.4, 10, 'concrete', 0)
    for i in range(6):
        x = -4.6+i*1.0; box(x-.14, x+.14, -3.6, -1.9, 4.16, 5.12, 'steel', .02); box(x-.15, x+.15, -3.62, -1.88, 5.12, 5.17, 'black', .01, proxy=False)
        if i < 5: box(x+.14, x+.46, -2.9, -2.86, 4.35, 5.05, 'orange', .02, proxy=False); box(x+.54, x+.86, -2.9, -2.86, 4.35, 5.05, 'orange', .02, proxy=False)
    text('Haze', (-3.6, Y0+.03, 7.0), .62, (math.pi/2, 0, math.pi), 'white', 'CENTER')
    # kiosk
    for (a, b, c, d) in ((3.0, 5.0, -4.2, -4.12), (3.0, 5.0, -2.2, -2.12), (3.0, 3.08, -4.2, -2.12), (4.92, 5.0, -4.2, -2.12)): box(a, b, c, d, 4.16, 5.1, 'bronze', .015)
    for x in (3.04, 4.96):
        for y in (-4.16, -2.16): box(x-.04, x+.04, y-.04, y+.04, 5.1, 6.4, 'bronze', .006)
    box(2.9, 5.1, -4.3, -2.02, 6.4, 6.62, 'bronze', .02); box(3.2, 4.8, -4.0, -2.3, 6.36, 6.4, 'panel' if not dead else 'white', 0, proxy=False)
    # escalator down to the platform
    y0, y1, z0 = 4.9, 12.2, 4.16; x0, x1 = 5.95, 7.1; n = 32
    for i in range(n):
        ya = y0+(y1-y0)*i/n; z = z0*(1-(i+1)/n); box(x0, x1, ya, ya+(y1-y0)/n+.012, z-.4, z, 'steel', .004, proxy=False)
        box(x0, x1, ya-.004, ya+.016, z+z0/n-.02, z+z0/n+.0, 'black', 0, proxy=False)
    mesh('ramp', [(x0, y0, z0), (x1, y0, z0), (x1, y1, 0), (x0, y1, 0)], [(0, 1, 2, 3)], 'steel', proxy=True).hide_render = True
    for x in (x0-.17, x1+.03):
        v = [(x, y0-.9, z0), (x, y0, z0), (x, y1, 0), (x, y1+.9, 0), (x, y1+.9, .92), (x, y1, .92), (x, y0, z0+.92), (x, y0-.9, z0+.92)]; v += [(p[0]+.14, p[1], p[2]) for p in v]
        f = [(0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5), (8, 15, 14, 9), (9, 14, 13, 10), (10, 13, 12, 11), (7, 6, 14, 15), (6, 5, 13, 14), (5, 4, 12, 13), (3, 11, 12, 4), (0, 7, 15, 8)]
        mesh('balustrade', v, f, 'steel', True)
        xx = x+.07; tube([(xx, y0-.95, z0+.5), (xx, y0-1.02, z0+.75), (xx, y0-.9, z0+.97), (xx, y0, z0+.97), (xx, y1, .97), (xx, y1+.9, .97), (xx, y1+1.02, .75), (xx, y1+.95, .5)], .045, 'rubber', 12)
    v = [(x0-.17, y0, 3.75), (x1+.17, y0, 3.75), (x1+.17, y1, -.02), (x0-.17, y1, -.02), (x0-.17, y0, 4.1), (x1+.17, y0, 4.1), (x1+.17, y1, 0), (x0-.17, y1, 0)]
    mesh('truss', v, BF, 'steel', True)

def tiles_z(z, dead):
    before = set(bpy.data.objects); tiles(-9.2, 9.2, Y0, 4.8, dead, 21)
    for o in set(bpy.data.objects)-before: o.location.z = z
    box(-9.3, 9.3, Y0, 4.8, z-.06, z-.012, 'grout', 0)

def phone(dead, at=(8.42, 60.)):
    x, y = at
    box(x-.02, x+.26, y-.42, y+.42, .0, 2.1, 'steel', .02); box(x-.42, x+.0, y-.42, y-.385, .95, 2.1, 'steel', .01); box(x-.42, x+.0, y+.385, y+.42, .95, 2.1, 'steel', .01); box(x-.42, x+.0, y-.42, y+.42, 2.06, 2.12, 'steel', .01)
    box(x-.40, x-.02, y-.40, y+.40, 2.12, 2.36, 'phonesign', .015)
    text('Phone', (x-.405, y, 2.235), .19, (math.pi/2, 0, -math.pi/2), 'white', 'CENTER')
    if not dead: box(x-.38, x-.05, y-.36, y+.36, 2.045, 2.06, 'panel', 0, proxy=False)
    box(x-.15, x-.01, y-.15, y+.30, 1.18, 1.80, 'black', .02); box(x-.165, x-.15, y+.01, y+.25, 1.62, 1.74, 'steel', .006, proxy=False)
    for r in range(4):
        for c in range(3): box(x-.172, x-.15, y+.02+c*.07, y+.07+c*.07, 1.52-r*.06, 1.565-r*.06, 'steel', .006, proxy=False)
    box(x-.17, x-.15, y+.04, y+.24, 1.21, 1.28, 'steel', .008, proxy=False)
    if dead: hx, hy, hz, sw = x-.24, y-.09, .62, .35
    else: hx, hy, hz, sw = x-.21, y-.075, 1.5, 0
    tube([(hx, hy, hz-.10), (hx+.0, hy, hz+.10)], .019, 'black', 12)
    for dz in (-.11, .11): lathe([(0, -.03), (.03, -.03), (.036, 0), (.03, .03), (0, .03)], (hx+.02, hy, hz+dz), 'black', 20)
    p = [(x-.1, y-.05, 1.2)]
    for k in range(60):
        t = k/59; a = t*56; sag = -math.sin(t*math.pi)*(.42 if not dead else .12); p.append((x-.1+(hx+.0-x+.1)*t+.012*math.cos(a), y-.05+(hy-y+.05)*t+.012*math.sin(a), 1.2+(hz-.14-1.2)*t+sag))
    tube(p, .0045, 'steel', 6)

def pids(x, y, dead):
    box(x-.95, x+.95, y-.09, y+.09, 2.55, 3.0, 'black', .015); box(x-.99, x+.99, y-.10, y+.10, 2.99, 3.03, 'steel', .008, proxy=False)
    for dx in (-.7, .7): tube([(x+dx, y, 3.0), (x+dx, y, 8.6)], .018, 'steel', 8)

def tunnel(dead):
    if dead:
        n = 48; v = []; f = []      # end wall with two bores
        box(-10, 10, Y1, Y1+.4, 3.9, 9.6, 'concrete', 0); box(-.45, .45, Y1, Y1+.4, -3.2, 3.9, 'concrete', 0)
        for s in (1, -1): box(*sorted((s*4.0, s*10)), Y1, Y1+.4, -3.2, 3.9, 'concrete', 0)
        for cx in (-2.2, 2.2):
            v = []; f = []
            for y in (Y1+.05, Y1+30):
                for k in range(n): t = 2*math.pi*k/n; v.append((cx+1.70*math.cos(t), y, 1.0+2.35*math.sin(t)))
            q = [];     # the wall around each bore: square outside, round inside
            for k in range(n):
                t = 2*math.pi*k/n; c_, s_ = math.cos(t), math.sin(t); m_ = max(abs(c_), abs(s_)); q.append((cx+min(1.76, 99)*c_/m_*1.0, Y1+.05, .35+3.56*s_/m_))
            i0 = [(cx+1.70*math.cos(2*math.pi*k/n), Y1+.05, 1.0+2.35*math.sin(2*math.pi*k/n)) for k in range(n)]
            mesh('portal', q+i0, [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], 'concrete', True)
            box(cx-2, cx+2, Y1+29, Y1+29.2, -2, 4, 'black', 0, proxy=False)
            mesh('bore', v, [(k, (k+1) % n, n+(k+1) % n, n+k) for k in range(n)], 'concrete2', True, smooth=True)
    else:
        n = 40                        # a clean concrete lip, then nothing but sea
        v = []; f = []
        for r, y in ((R-.02, Y1), (R-.02, Y1+1.2), (R+1.5, Y1+1.2)):
            for k in range(n+1): t = -.12+(math.pi+.24)*k/n; x, z = arc(t, r); v.append((x, y, z))
        for i in range(2):
            for k in range(n): f.append((i*(n+1)+k, i*(n+1)+k+1, (i+1)*(n+1)+k+1, (i+1)*(n+1)+k))
        mesh('lip', v, f, 'concrete2', True, smooth=False)

# ---------------------------------------------------------------- the train
# after the original 1976 rohr cars: 22.86 x 3.09 x 3.30 m, floor 1.016 above the rail (so only 2.28 m stands above the
# platform), widest just above the floor, sides leaning in to the roof. aluminium, brown window band, brown front.
WAIST, TOPZ = (1.545, .14), (1.285, 2.02)
def sx(z):
    if z <= WAIST[1]: return 1.545-(WAIST[1]-z)*.05
    if z <= TOPZ[1]: return WAIST[0]+(TOPZ[0]-WAIST[0])*(z-WAIST[1])/(TOPZ[1]-WAIST[1])
    return TOPZ[0]
def rounded(pts, r, n=6):
    """polygon with rounded corners (r may be a list)"""
    out = []; m = len(pts)
    for i in range(m):
        p = Vector(pts[i]); a = Vector(pts[i-1]); b = Vector(pts[(i+1) % m]); q = r[i] if isinstance(r, (list, tuple)) else r
        if q <= 0: out.append(tuple(p)); continue
        u, w = (a-p).normalized(), (b-p).normalized(); ang = u.angle(w); d = q/math.tan(ang/2); c = p+(u+w).normalized()*(q/math.sin(ang/2)); s0 = p+u*d-c; s1 = p+w*d-c; t0 = math.atan2(s0.y, s0.x); dt = (math.atan2(s1.y, s1.x)-t0+math.pi) % (2*math.pi)-math.pi
        out += [(c.x+q*math.cos(t0+dt*k/n), c.y+q*math.sin(t0+dt*k/n)) for k in range(n+1)]
    return out
def rr(a, b, c, d, r): return rounded([(a, c), (b, c), (b, d), (a, d)], r)
def plate(loops, th, mat, M, proxy=False):
    """flat sheet with holes: first loop is the outline, the rest are cut out. local xy -> M, thickness along local z, centred"""
    cu = bpy.data.curves.new('pl', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'BOTH'; cu.extrude = th/2
    for L in loops:
        sp = cu.splines.new('POLY'); sp.points.add(len(L)-1); sp.use_cyclic_u = True
        for p, q in zip(sp.points, L): p.co = (q[0], q[1], 0, 1)
    o = bpy.data.objects.new('pl', cu); o.matrix_world = M; cu.materials.append(MATS[mat]); bpy.context.collection.objects.link(o); o['below'] = False
    if proxy:
        L = loops[0]; v = [tuple(M @ Vector((p[0], p[1], 0))) for p in L]; _proxy(v, [tuple(range(len(v)))])
    return o
def solid(fn, us, vs, mat, smooth=True, close=False):
    """parametric patch"""
    v = [fn(u, w) for u in us for w in vs]; n = len(vs); f = [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(len(us)-1) for j in range(n-1)]
    return mesh('patch', v, f, mat, smooth=smooth)

def seat(T, x0, x1, y, fw, col, aisle):
    """one double seat: cream fibreglass shell, vinyl pads, padded aisle armrest, chrome rail. fw = facing (+1/-1 along y)"""
    B = lambda *a, **k: box(*a, M=T, proxy=False, **k); Y = lambda *q: sorted(y+fw*v for v in q)
    a, b = sorted((x0, x1)); mid = (a+b)/2
    B(a, b, *Y(-.30, -.235), .30, .90, 'shell', bevel=.028); B(a, b, *Y(-.26, .20), .30, .372, 'shell', bevel=.03)     # shell back + pan
    for p, q in ((a+.03, mid-.012), (mid+.012, b-.03)):
        B(p, q, *Y(-.245, -.165), .46, .875, col, bevel=.034); B(p, q, *Y(-.20, .215), .355, .455, col, bevel=.038)
    e = b if aisle > 0 else a; X = sorted((e, e-aisle*.045))
    B(*X, *Y(-.28, .12), .28, .60, 'shell', bevel=.02); B(*sorted((e+aisle*.012, e-aisle*.058)), *Y(-.21, .15), .60, .645, col, bevel=.02)
    B(a+.04, b-.05, *Y(-.22, .14), 0, .30, 'pedestal', bevel=.01)
    zt = .955; yy = y-fw*.268; tube([tuple(T @ Vector(p)) for p in ((a+.03, yy, .89), (a+.035, yy, zt-.02), (a+.06, yy, zt), (b-.06, yy, zt), (b-.035, yy, zt-.02), (b-.03, yy, .89))], .0135, 'chrome', 10)

def car(cx, cy, z0=0., proxy=True, number='1201', dest='Haze', cab=(1, -1)):
    T = Matrix.Translation((cx, cy, z0)); L = 11.43; doors = (-7.15, 0., 7.15); DW = .64
    tilt = math.atan2(WAIST[0]-TOPZ[0], TOPZ[1]-WAIST[1]); H = (TOPZ[1]-WAIST[1])/math.cos(tilt)
    def side(s, off=0.):   # local x = along car, y = up the leaning wall
        ey = Vector((-s*math.sin(tilt), 0, math.cos(tilt))); ex = Vector((0, 1, 0)); ez = ex.cross(ey); o = Vector((s*WAIST[0], 0, WAIST[1]))+Vector((s*math.cos(tilt), 0, math.sin(tilt)))*off
        return T @ Matrix(((ex.x, ey.x, ez.x, o.x), (ex.y, ey.y, ez.y, o.y), (ex.z, ey.z, ez.z, o.z), (0, 0, 0, 1)))
    z1, z2 = .66, 1.56                      # brown band, measured up the wall
    W1, W2 = .735, 1.515
    # window bays between doors, like the real plan: long picture windows, one short one hard against each door
    bays = []
    for a, b in ((doors[0]+DW, doors[1]-DW), (doors[1]+DW, doors[2]-DW)):
        p = a+1.12; w = (b-a-2.24)/3; bays += [(p+i*w+.045, p+(i+1)*w-.045) for i in range(3)]      # three together, blank panel by the doors
    bays += [(doors[2]+DW+.55, doors[2]+DW+1.85), (-doors[2]-DW-1.85, -doors[2]-DW-.55)]
    segs = [(-L+.10, doors[0]-DW), (doors[0]+DW, doors[1]-DW), (doors[1]+DW, doors[2]-DW), (doors[2]+DW, L-.10)]
    for s in (1, -1):
        M = side(s); Mi = side(s, -.075); Mg = side(s, -.018); Mr = side(s, .004)
        for a, b in segs:
            ho = [rr(p, q, W1, W2, .10) for p, q in bays if a <= p and q <= b]; hc = []
            if abs(a) > 10 or abs(b) > 10:   # cab side window
                c0, c1 = (a+.42, a+.98) if a < -10 else (b-.98, b-.42); hc = [rr(c0, c1, W1+.05, W2, .09)]
            plate([[(a, 0), (b, 0), (b, z1), (a, z1)]], .012, 'alu', M, proxy); plate([[(a, z2), (b, z2), (b, H), (a, H)]], .012, 'alu', M, proxy)
            plate([[(a, z1), (b, z1), (b, z2), (a, z2)]]+ho+hc, .012, 'band', M)
            for h in ho+hc:
                c = Vector((sum(p[0] for p in h)/len(h), sum(p[1] for p in h)/len(h))); w_ = max(p[0] for p in h)-min(p[0] for p in h); h_ = max(p[1] for p in h)-min(p[1] for p in h)
                inn = [(c.x+(p[0]-c.x)*(1-.052/w_), c.y+(p[1]-c.y)*(1-.052/h_)) for p in h]; plate([h, inn], .022, 'rubber', Mr); plate([h, inn], .02, 'rubber', Mi); plate([h], .003, 'window', Mg)
            plate([[(a, -.05), (b, -.05), (b, H), (a, H)]]+[[(p[0], p[1]) for p in h] for h in ho+hc], .01, 'grain', Mi)
            plate([[(a, .30), (b, .30), (b, .306), (a, .306)]], .0125, 'seam', M)
            v = [(s*sx(-.55), a, -.55), (s*sx(-.55), b, -.55), (s*WAIST[0], b, WAIST[1]), (s*WAIST[0], a, WAIST[1])]; mesh('skirt', [tuple(T @ Vector(p)) for p in v], [(0, 1, 2, 3)], 'alu', proxy)
        for d in doors:
            v = [(s*sx(-.55), d-DW, -.55), (s*sx(-.55), d+DW, -.55), (s*(sx(-.02)), d+DW, -.02), (s*sx(-.02), d-DW, -.02)]; mesh('skirt', [tuple(T @ Vector(p)) for p in v], [(0, 1, 2, 3)], 'alu', proxy)
            box(*sorted((s*1.40, s*1.56)), d-DW, d+DW, -.035, 0, 'alu', .004, M=T, proxy=False)
            plate([[(d-DW, 1.84), (d+DW, 1.84), (d+DW, H), (d-DW, H)]], .012, 'alu', M, proxy)
            Md = side(s, -.03)
            plate([rr(d-DW-.05, d+DW+.05, -.14, 1.90, .07), rr(d-DW-.012, d+DW+.012, -.13, 1.862, .045)], .016, 'rubber', side(s, .003))
            for q in (-1, 1):
                a, b = sorted((d+q*.004, d+q*(DW-.004))); h = rr(a+.105, b-.105, .60, 1.56, .09)
                plate([[(a, -.13), (b, -.13), (b, z1-.12), (a, z1-.12)]], .03, 'alu', Md, proxy); plate([[(a, z1-.12), (b, z1-.12), (b, 1.84), (a, 1.84)], h], .03, 'alu', Md)
                c = Vector(((a+b)/2, 1.08)); inn = [(c.x+(p[0]-c.x)*(1-.05/.43), c.y+(p[1]-c.y)*(1-.05/.96)) for p in h]; plate([h, inn], .04, 'rubber', Md); plate([h], .003, 'window', Md)
                e = d+q*.004; plate([[(e, -.13), (e+q*.016, -.13), (e+q*.016, 1.84), (e, 1.84)]], .036, 'rubber', Md)
            o = lathe([(0, .02), (.03, .016), (.036, 0)], (0, 0, 0), 'doorlamp', 16); o.matrix_world = M @ Matrix.Translation((d, 1.90, .004*s)) @ (Matrix.Identity(4) if s > 0 else Matrix.Rotation(math.pi, 4, 'X'))
        # number by the first door
        for g_ in (1, -1):
          Mt = side(s, .009); plate([rr(g_*(L-1.2)-.24, g_*(L-1.2)+.24, 1.64, 1.80, .02)], .014, 'black', side(s, .002)); t = text(number, (0, 0, 0), .135, (0, 0, 0), 'ink', 'CENTER', .001); t.matrix_world = Mt @ Matrix.Translation((g_*(L-1.95), 1.725, 0)) @ (Matrix.Identity(4) if s > 0 else Matrix.Rotation(math.pi, 4, 'Y'))
    # roof: shallow, ribbed, rolled into the sides
    pr = [(-TOPZ[0], 2.02), (-1.262, 2.085), (-1.20, 2.14), (-1.05, 2.185), (-.7, 2.235), (0, 2.28), (.7, 2.235), (1.05, 2.185), (1.20, 2.14), (1.262, 2.085), (TOPZ[0], 2.02)]; m = len(pr)
    mesh('roof', [tuple(T @ Vector((x, y, z))) for y in (-L+.04, L-.04) for x, z in pr], [(k, k+1, m+k+1, m+k) for k in range(m-1)], 'alu', proxy, smooth=True)
    for x in (-.9, -.6, -.3, 0, .3, .6, .9):
        z = np.interp(x, [p[0] for p in pr], [p[1] for p in pr]); box(x-.012, x+.012, -L+.3, L-.3, z, z+.012, 'alu', .003, M=T, proxy=False)
    for y in (-6.4, 6.4): box(-.75, .75, y-1.5, y+1.5, 2.2, 2.33, 'greyroof', .05, M=T, proxy=False)
    # ends
    for g in (1, -1):
        def face(off): return T @ Matrix(((-g, 0, 0, 0), (0, -g*.045, g, g*(L+off)), (0, 1, 0, 0), (0, 0, 0, 1)))      # local x right (seen from outside), y up, z out; leans back 45 mm/m
        F = face(0); prof = rounded([(-sx(-.42), -.42), (sx(-.42), -.42), (WAIST[0], WAIST[1]), (TOPZ[0], 2.02), (1.10, 2.19), (-1.10, 2.19), (-TOPZ[0], 2.02), (-WAIST[0], WAIST[1])], [.10, .10, .25, .12, .18, .18, .12, .25])
        def pan(k): return rounded([(k*.44, .16), (k*1.36, .16), (k*1.335, .42), (k*1.115, 1.93), (k*.44, 1.93)][::1 if k > 0 else -1], [.05, .16, .3, .17, .06][::1 if k > 0 else -1])
        dr = rr(-.36, .36, -.02, 1.74, .035); sg = rr(-.36, .36, 1.80, 2.02, .03)
        o = plate([[(p[0]*.965, p[1]*.975+.01) for p in prof], pan(1), pan(-1), dr, sg], .03, 'alu', face(-.02), proxy); o.data.bevel_depth = .045; o.data.bevel_resolution = 4; Fi = face(-.035)
        for k in (1, -1):
            ws = rounded([(k*.50, .80), (k*1.215, .80), (k*1.075, 1.86), (k*.50, 1.86)][::1 if k > 0 else -1], [.07, .13, .15, .07][::1 if k > 0 else -1]); plate([pan(k), ws], .03, 'band', Fi)
            c = Vector((k*.83, 1.33)); inn = [(c.x+(p[0]-c.x)*.94, c.y+(p[1]-c.y)*.955) for p in ws]; plate([ws, inn], .045, 'rubber', Fi); plate([ws], .004, 'windshield', Fi)
            for x, mt in ((.66, 'headlight'), (.99, 'marker')):
                Q = Fi @ Matrix.Translation((k*x, .45, .016)); o = lathe([(.118, 0), (.118, .022), (.098, .026), (.094, .008)], (0, 0, 0), 'chrome', 32); o.matrix_world = Q; o = lathe([(0, .014), (.06, .012), (.095, .004)], (0, 0, 0), mt, 32); o.matrix_world = Q
        hw = rr(-.235, .235, .82, 1.56, .04); plate([dr, hw], .03, 'band', Fi); plate([hw, rr(-.21, .21, .845, 1.535, .03)], .042, 'rubber', Fi); plate([hw], .004, 'windshield', Fi); plate([rr(-.17, .17, .93, 1.13, .015)], .006, 'linesign', face(-.028)); plate([sg], .02, 'black', Fi)
        t = text(dest, (0, 0, 0), .165, (0, 0, 0), 'flipdot', 'CENTER', .001); t.matrix_world = face(-.022) @ Matrix.Translation((0, 1.905, 0))
        for k in (1, -1): tube([tuple(F @ Vector(p)) for p in ((k*.40, .50, .05), (k*.40, .52, .085), (k*.40, 1.55, .085), (k*.40, 1.57, .05))], .011, 'chrome', 8)
        for i in range(4): box(-.92, .92, *sorted((g*(L+.02), g*(L+.13))), -.40+i*.05, -.368+i*.05, 'alu', .008, M=T, proxy=False)     # anticlimber
        box(-.16, .16, *sorted((g*(L-.05), g*(L+.32))), -.72, -.52, 'black', .03, M=T, proxy=False)
        for k in (1, -1): box(*sorted((k*.17, k*.33)), *sorted((g*(L-.02), g*(L+.22))), -.80, -.50, 'coupler', .015, M=T, proxy=False)
        # cab: a dark bulkhead behind the glass
        y = g*(L-1.35)
        for k in (1, -1): mesh('bulkhead', [tuple(T @ Vector((k*x, y, z))) for x, z in ((.40, 0), (1.45, 0), (1.45, .2), (1.225, 2.0), (1.1, 2.1), (.40, 2.1))], [tuple(range(6))], 'grain')
        box(-.40, .40, *sorted((y, y+g*.03)), 0, 2.0, 'band', 0, M=T, proxy=False)
        box(*sorted((g*-1.25, g*-.5)), *sorted((g*(L-.45), g*(L-.15))), .5, .85, 'black', .04, M=T, proxy=False)
    # inside
    box(-1.47, 1.47, -L+.1, L-.1, -.10, 0, 'carpet', 0, M=T, proxy=proxy)
    box(-.72, .72, -L+1.3, L-1.3, 2.10, 2.13, 'ceiling', 0, M=T, proxy=proxy)
    for y in np.arange(-L+2.4, L-1.4, 1.27): box(-.72, .72, y-.004, y+.004, 2.094, 2.101, 'band', 0, M=T, proxy=False)
    for s in (1, -1):
        mesh('cove', [tuple(T @ Vector(p)) for y in (-L+1.3, L-1.3) for p in ((s*.94, y, 2.075), (s*1.17, y, 1.965), (s*1.235, y, 1.80))], [(0, 1, 4, 3), (1, 2, 5, 4)], 'grain')
        y = -L+1.4
        while y < L-1.6: mesh('tube light', [tuple(T @ Vector(p)) for p in ((s*.725, y, 2.098), (s*.935, y, 2.073), (s*.935, y+1.18, 2.073), (s*.725, y+1.18, 2.098))], [(0, 1, 2, 3)], 'carlight'); y += 1.22
    P = lambda *q: tube([tuple(T @ Vector(p)) for p in q], .0165, 'chrome', 12)
    for d in doors:
        P((0, d-.3, 0), (0, d-.3, 2.1)); P((0, d+.3, 0), (0, d+.3, 2.1))
        for sg_ in (1, -1):
            for q in (1, -1): P((sg_*.52, d+q*.80, 0), (sg_*.52, d+q*.80, 2.1)); box(*sorted((sg_*.56, sg_*1.40)), *sorted((d+q*.79, d+q*.83)), 0, .92, 'shell', .015, M=T, proxy=False)
    for a, b, fw in ((doors[0]+.95, -.95-.05, 1), (.95+.05, doors[2]-.95, -1), (doors[2]+.95, L-1.5, -1), (-L+1.5, doors[0]-.95, 1)):
        k = max(1, round((b-a)/.80)); st = (b-a)/k
        for i in range(k):
            y = a+(i+.5)*st+fw*.04
            for s in (1, -1): seat(T, s*1.385, s*.42, y, fw, 'vorange' if (i+(s > 0)*0) % 2 else 'vmustard', -s)
            if i % 2 == 0:
                for s in (1, -1): P((s*.47, y-fw*.268, .95), (s*.47, y-fw*.268, 2.1))

def island(dead):
    r = random.Random(2)
    blob((HOLE[0], HOLE[1], -2.1), 2.5, 'rock', 5, .66, 5, proxy=True)
    for k in range(38):
        a = r.uniform(0, 6.3); d = r.uniform(.3, 2.7); blob((HOLE[0]+d*math.cos(a), HOLE[1]+d*1.25*math.sin(a), -.75-.18*d+r.uniform(-.05, .2)), r.uniform(.12, .42), 'rock', 40+k, .75)
    for k in range(9):    # slabs that used to be ceiling
        a = r.uniform(0, 6.3); d = r.uniform(1.1, 2.5); M = Matrix.Translation((HOLE[0]+d*math.cos(a), HOLE[1]+1.25*d*math.sin(a), -.45)) @ Matrix.Rotation(r.uniform(0, 6), 4, 'Z') @ Matrix.Rotation(r.uniform(.25, .9), 4, 'X') @ Matrix.Rotation(r.uniform(-.3, .3), 4, 'Y')
        s = r.uniform(.28, .62); box(-s, s, -s*.8, s*.8, -.10, .10, 'concrete', .02, M=M)
        for q in range(3): p = M @ Vector((s*.9, r.uniform(-.5, .5), 0)); tube([p, p+Vector((r.uniform(-.1, .5), r.uniform(-.3, .3), r.uniform(.1, .5))), p+Vector((r.uniform(-.1, .8), r.uniform(-.5, .5), r.uniform(.2, .8)))], .009, 'bark', 6)

def tree():
    TWIGS.clear()
    r = random.Random(11); tips = []
    def grow(p, d, L, rad, lv):
        n = 6; pts = [p]; rs = [rad]
        for i in range(n):
            d = (d+Vector((r.gauss(0, .17), r.gauss(0, .17), r.gauss(.05 if lv < 3 else -.03, .12)))).normalized(); p = p+d*(L/n); pts.append(p); rs.append(rad*(1-.38*(i+1)/n))
            if lv >= 3: tips.append((p, lv))
            if lv in (2, 3) and abs(d.z) < .45: TWIGS.append(p.copy())
        tube(pts, rad, 'bark', 12 if lv < 2 else 7, radii=rs)
        if lv == 5: return
        for k in range(3 if lv in (0, 1, 2) else 2):
            ax = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .5))).cross(d).normalized(); a = r.uniform(.35, .85); nd = (Matrix.Rotation(a, 3, ax) @ d); nd.z = max(nd.z, -.05)+(.08 if lv < 3 else 0)
            grow(p if k < 2 else pts[4], nd.normalized(), L*r.uniform(.66, .84), rs[-1]*(.80 if k == 0 else .62), lv+1)
    grow(Vector((HOLE[0]-.1, HOLE[1], -.75)), Vector((-.10, .06, 1)).normalized(), 1.55, .17, 0)
    # blossom: real five-petal flowers, thousands of them
    rng = np.random.default_rng(5); T = np.array([tuple(p) for p, _ in tips]); N_ = 26000
    c = T[rng.integers(0, len(T), N_)]+rng.normal(0, .075, (N_, 3)); petals(c, rng, .021, 'petal')
    fl = np.stack([rng.normal(HOLE[0], 1.9, 2600), rng.normal(HOLE[1], 2.6, 2600), np.full(2600, 0.)], 1); return fl

TWIGS = []
def birds():
    """a few sparrows on twigs that face the platform"""
    r = random.Random(4); c = [p for p in TWIGS if p.x > .1 and .7 < p.z < 3.0 and p.y < 42.6]; r.shuffle(c); got = []
    for p in c:
        if all((p-q).length > .42 for q in got): got.append(p); sparrow((p.x, p.y, p.z+.052), r.uniform(-1.4, .4), 1.25, r.uniform(-.9, .9))
        if len(got) == 5: break
    sparrow((4.98, 39.35, .055), 2.5, 1.15, .5); sparrow((4.55, 38.15, .055), -1.2, 1.15, -.4)
    print('birds', [tuple(round(v, 2) for v in p) for p in got], flush=True)

def petals(c, rng, size, mat):
    m = len(c); Q = rng.normal(size=(m, 3)); Q /= np.linalg.norm(Q, axis=1)[:, None]; A = np.cross(Q, rng.normal(size=(m, 3))); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(Q, A); V = []; s = size*rng.uniform(.75, 1.25, m)[:, None]
    for k in range(5):
        for r, da, h in ((.12, 0, 0), (.75, -.5, .25), (1.05, 0, .38), (.75, .5, .25)):
            t = 2*math.pi*k/5+da; V.append(c+s*r*(A*math.cos(t)+B*math.sin(t))+Q*s*h)
    V = np.stack(V, 1).reshape(-1, 3); q = np.arange(m*20).reshape(-1, 4); fast('petals', V, q, mat)

def roof_hole():
    """the ragged shaft up to the sky, roots, ivy"""
    n, m = 64, 14; v = []; f = []
    for i in range(m):
        for k in range(n):
            t = 2*math.pi*k/n; z = 8.5+max(i-1, 0)*.7+(.45 if i == 0 else 0); g = 1+.22*noise.noise(Vector((math.cos(t)*1.6, math.sin(t)*1.6, z*.5)))+.10*noise.noise(Vector((math.cos(t)*5, math.sin(t)*5, z*1.7))); r = (3.35-.10*i)*g if i else 5.6
            v.append((HOLE[0]+r*math.cos(t)*.95, HOLE[1]+r*1.2*math.sin(t), z+.25*noise.noise(Vector((t*2, z, 3)))))
    for i in range(m-1):
        for k in range(n): f.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k))
    mesh('shaft', v, f, 'earth', True, smooth=True)
    r = random.Random(6); rng = np.random.default_rng(9); lv = []
    for k in range(85):
        t = r.uniform(0, 6.283); d = r.uniform(2.55, 3.3); p = Vector((HOLE[0]+d*math.cos(t), HOLE[1]+1.2*d*math.sin(t), 8.3)); L = r.uniform(.6, 4.6) if k % 3 else r.uniform(2, 6); pts = [p]
        for i in range(12): p = p+Vector((r.gauss(0, .04), r.gauss(0, .04), -L/12)); pts.append(p); lv += [tuple(p+Vector((r.gauss(0, .05), r.gauss(0, .05), r.gauss(0, .06)))) for _ in range(6 if k % 2 else 0)]
        tube(pts, r.uniform(.006, .022), 'bark', 5)
    c = np.array(lv); m = len(c); Q = rng.normal(size=(m, 3))*[1, 1, .4]; Q /= np.linalg.norm(Q, axis=1)[:, None]; dn = np.array([0, 0, -1.])+rng.normal(0, .3, (m, 3)); S = np.cross(Q, dn); S /= np.linalg.norm(S, axis=1)[:, None]; s = rng.uniform(.03, .075, m)[:, None]
    V = np.stack([c, c+s*(.5*S+.5*dn), c+s*1.15*dn, c+s*(-.5*S+.5*dn)], 1).reshape(-1, 3); fast('ivy', V, np.arange(m*4).reshape(-1, 4), 'leaf')

def small_things(dead):
    bx, by = 7.4, 31.
    for y in (15., 31., 47., 64.): bench(7.4, y, dead)
    for y in (17.5, 45., 57.): bench(-7.4, y, dead)
    if not dead:   # whoever was here left about a minute ago
        z = .47
        lathe([(0, 0), (.032, 0), (.042, .10), (.043, .105), (.039, .10), (.030, .01), (0, .01)], (bx-.05, by+.25, z), 'white', 24); lathe([(0, 0), (.0385, 0)], (bx-.05, by+.25, z+.082), 'brown', 24)
        # umbrella, open, on the floor
        c = Vector((6.35, 33.3, .33)); M = Matrix.Translation(c) @ Matrix.Rotation(1.12, 4, 'Y') @ Matrix.Rotation(.4, 4, 'Z'); n = 8; v = []; f = []
        rings = [(0., .30), (.16, .28), (.32, .20), (.44, .09), (.52, -.03)]
        for i, (q, h) in enumerate(rings):
            for k in range(n*4): t = 2*math.pi*k/(n*4); cr = 1-.09*(1-abs(math.cos(t*n/2)))*i/4; v.append(tuple(M @ Vector((q*cr*math.cos(t), q*cr*math.sin(t), h-.03*(1-abs(math.cos(t*n/2)))*i/4))))
        for i in range(4):
            for k in range(n*4): f.append((i*32+k, i*32+(k+1) % 32, (i+1)*32+(k+1) % 32, (i+1)*32+k))
        mesh('umbrella', v, f, 'red', smooth=True); tube([tuple(M @ Vector(p)) for p in ((0, 0, .36), (0, 0, -.42), (.02, 0, -.47), (.06, 0, -.48), (.085, 0, -.45))], .008, 'steel', 8)
    else:
        r = random.Random(3); rng = np.random.default_rng(2)
        for k in range(140):   # crumbs of ceiling, more of them near the hole
            s = r.choice((1, -1)); y = r.gauss(HOLE[1], 7) if k % 2 else r.uniform(8, 70); blob((s*r.uniform(4.9, 8.5), y, .0), r.uniform(.015, .10), 'rock', 200+k, .7, 2)
        for k in range(26):    # ferns coming up through the grout
            s = 1 if k % 3 else -1; x = s*(8.5-abs(r.gauss(0, .5))); y = r.uniform(12, 70); lv = []
            for q in range(13):
                a = r.uniform(0, 6.3); L = r.uniform(.25, .6)
                for i in range(1, 16):
                    t = i/15; p = np.array((x+math.cos(a)*L*t*.8, y+math.sin(a)*L*t*.8, L*(1.3*t-1.1*t*t))); w = .10*L*(1-t)+.012; sd = np.array((-math.sin(a), math.cos(a), 0)); fw = np.array((math.cos(a), math.sin(a), .1))*.02
                    for g in (1, -1): lv.append([p, p+sd*g*w*.5+fw*1.2, p+sd*g*w*1.6+fw*.6-np.array((0, 0, w*.35)), p+sd*g*w*.5-fw*.7])
            fast('fern', np.array(lv).reshape(-1, 3), np.arange(len(lv)*4).reshape(-1, 4), 'leaf')

# ---------------------------------------------------------------- the things that are secretly links
CLOCK = (6.35, 34.4, 3.12, .40); MAPCASE = (4.35, 7.05, 4.16); PAPER = (7.95, 18.6); NOTE = (4.62, 39.0); CASE = (7.4, 30.35)
def site_things(dead):
    # station clock, two faces, on rods from the crown
    x, y, z, r_ = CLOCK
    for f in (1, -1):
        lathe([(0, 0), (r_, 0)], (0, 0, 0), 'clockface', 64).matrix_world = Matrix.Translation((x, y-f*.082, z)) @ Matrix.Rotation(f*math.pi/2, 4, 'X')
        o = lathe([(r_-.004, 0), (r_, .022), (r_+.045, .022), (r_+.055, 0), (r_+.055, -.09)], (0, 0, 0), 'bronze', 64); o.matrix_world = Matrix.Translation((x, y-f*.085, z)) @ Matrix.Rotation(f*math.pi/2, 4, 'X')
    for dx in (-.16, .16): tube([(x+dx, y, z+r_-.02), (x+dx, y, 8.4)], .014, 'bronze', 8)
    # newspaper box: blue, wire rack, window full of yesterday
    x, y = PAPER; T = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(-.12 if not dead else .25, 4, 'Z') @ (Matrix.Rotation(.05, 4, 'X') if dead else Matrix.Identity(4))
    B = lambda *a, **k: box(*a, M=T, **k)
    B(-.24, .22, -.25, .25, .42, 1.12, 'newsblue', bevel=.03); B(-.20, .20, -.21, .21, .04, .42, 'newsblue', bevel=.02, proxy=False); B(-.26, .24, -.27, .27, 0, .05, 'black', bevel=.01, proxy=False)
    B(-.252, -.238, -.19, .19, .60, 1.04, 'rubber', bevel=.004, proxy=False); B(-.256, -.250, -.175, .175, .615, 1.025, 'newsprint', bevel=0, proxy=False)
    B(-.275, -.245, -.10, .10, .52, .55, 'chrome', bevel=.01, proxy=False); B(-.14, .14, -.10, .14, 1.12, 1.22, 'newsblue', bevel=.02, proxy=False); B(-.145, -.139, -.03, .07, 1.15, 1.19, 'chrome', bevel=.002, proxy=False)
    # a suitcase someone put down
    x, y = CASE; z = .472; M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(.10, 4, 'Z'); B = lambda *a, **k: box(*a, M=M, proxy=False, **k)
    B(-.10, .10, -.30, .30, 0, .42, 'leather', bevel=.035)
    for q in (-.17, .17): B(-.104, .104, q-.016, q+.016, -.002, .424, 'strap', bevel=.006); B(-.112, -.100, q-.022, q+.022, .24, .285, 'brass', bevel=.004)
    for a_ in (-1, 1):
        for b_ in (0, 1): B(*sorted((-.105, -.06)), *sorted((a_*.305, a_*.25)), *( (.0-.004, .05) if b_ == 0 else (.37, .424)), 'brass', bevel=.008)
    tube([tuple(M @ Vector(p)) for p in ((0, -.085, .42), (0, -.08, .455), (0, -.05, .47), (0, .05, .47), (0, .08, .455), (0, .085, .42))], .011, 'strap', 10)
    tube([tuple(M @ Vector(p)) for p in ((-.01, .085, .45), (-.07, .10, .40), (-.112, .105, .34))], .0025, 'strap', 6); B(-.120, -.114, .065, .150, .215, .345, 'paper', bevel=.002)
    # somebody's field notebook, binoculars, a pencil
    x, y = NOTE; M = Matrix.Translation((x, y, .006)) @ Matrix.Rotation(-1.25, 4, 'Z')
    for sd in (1, -1):
        v = []; n = 14
        for i in range(n+1):
            t = i/n; u = sd*t*.155; h = .004+.018*math.sin(min(1, t*1.25)*math.pi)**.8*(1-t*.55)
            v += [tuple(M @ Vector((u, -.115, h))), tuple(M @ Vector((u, .115, h)))]
        mesh('page', v, [(2*i, 2*i+2, 2*i+3, 2*i+1) for i in range(n)], 'notepage', smooth=True)
        box(*sorted((sd*.002, sd*.162)), -.12, .12, 0, .004, 'leather', .001, M=M, proxy=False)
    P = M @ Matrix.Translation((.27, .02, 0)) @ Matrix.Rotation(.5, 4, 'Z')
    for q in (-.036, .036):
        o = lathe([(0, .001), (.022, .001), (.027, 0), (.029, .02), (.028, .07), (.020, .095), (.019, .125), (.021, .13), (.021, .15), (.016, .152), (0, .148)], (0, 0, 0), 'black', 28); o.matrix_world = P @ Matrix.Translation((q, 0, .030)) @ Matrix.Rotation(-math.pi/2, 4, 'X')
    box(-.02, .02, .05, .09, .02, .045, 'black', .006, M=P, proxy=False); o = lathe([(0, -.012), (.012, -.012), (.012, .012), (0, .012)], (0, 0, 0), 'black', 20); o.matrix_world = P @ Matrix.Translation((0, .085, .05)) @ Matrix.Rotation(math.pi/2, 4, 'X')
    tube([tuple(P @ Vector((-.036+.13*math.sin(t*2.2)*t, .12+.16*t+.05*math.cos(t*5), .006))) for t in np.linspace(0, 1.4, 30)], .003, 'strap', 6)
    tube([tuple(M @ Vector(p)) for p in ((.02, -.05, .030), (.11, .06, .026))], .0036, 'vmustard', 6)

def mapcase(dead):
    """the system map, lit from inside, bolted to the mezzanine parapet so you meet it first"""
    M = Matrix.Translation(MAPCASE) @ Matrix.Rotation(-.62, 4, 'Z')      # local -y faces the visitor
    box(-.80, .80, -.02, .10, .72, 1.92, 'bronze', .02, M=M); box(-.72, .72, -.026, -.018, .80, 1.84, 'mapface', 0, M=M, proxy=False)
    for x in (-.74, .74): box(x-.035, x+.035, .01, .08, -.2, .74, 'bronze', .008, M=M)

def sparrow(at, yaw, k=1., head=0.):
    """small brown bird. body of revolution, tail, folded wings, stout little bill."""
    M = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4); R2 = M @ Matrix.Rotation(-.55, 4, 'Y')
    def egg(c, rx, ry, rz, mat, RM, taper=0):
        v = []; f = []; n = 24; m = 14
        for i in range(m+1):
            p = math.pi*i/m
            for j in range(n): a = 2*math.pi*j/n; x = -math.cos(p); w = math.sin(p)*(1+taper*x); v.append(tuple(RM @ Vector((c[0]+rx*x, c[1]+ry*w*math.cos(a), c[2]+rz*w*math.sin(a)))))
        for i in range(m):
            for j in range(n): f.append((i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j))
        mesh('egg', v, f, mat, smooth=True)
    egg((0, 0, 0), .052, .034, .035, 'bird', R2, .18); egg((.004, 0, -.006), .046, .031, .032, 'birdbelly', R2, .2)
    H_ = M @ Matrix.Translation((.045, 0, .044)) @ Matrix.Rotation(head, 4, 'Z'); egg((0, 0, 0), .024, .021, .021, 'birdcap', H_); egg((.004, 0, -.005), .0225, .0195, .018, 'birdbelly', H_)
    lathe([(.0065, 0), (.0045, .007), (0, .014)], (0, 0, 0), 'horn', 10).matrix_world = H_ @ Matrix.Translation((.021, 0, -.001)) @ Matrix.Rotation(math.pi/2, 4, 'Y')
    for s in (1, -1): egg((.012, s*.0165, .004), .0028, .0028, .0028, 'black', H_); egg((-.014, s*.029, .006), .044, .008, .020, 'birdwing', R2, -.35)
    box(-.115, -.03, -.011, .011, -.004, .003, 'birdwing', .001, M=R2, proxy=False)
    for s in (1, -1): tube([tuple(M @ Vector((-.002, s*.011, -.024))), tuple(M @ Vector((.004, s*.012, -.050)))], .0014, 'horn', 5)

def build_ride():
    reset(); materials(False); emit('carlight', (1., .74, .42), 2.6); emit('doorlamp', (1., .3, .05), 2); emit('panel', (1, 1, 1), 1); emit('headlight', (1., .9, .7), 1); emit('marker', (1., .02, .01), .8); emit('flipdot', (.95, .85, .2), 1.6)
    car(0, 0)
    # things left on seats
    lathe([(0, 0), (.032, 0), (.042, .10), (.043, .105), (.039, .10), (.030, .01), (0, .01)], (-1.15, 1.72, .47), 'white', 24)

def build(world):
    if world == 'ride': return build_ride()
    reset(); dead = world == 'dead'; materials(dead)
    for nm, c in (('newsblue', (.015, .06, .22)), ('strap', (.05, .018, .010)), ('paper', (.72, .66, .52)), ('notepage', (.74, .70, .58)), ('newsprint', (.62, .60, .54)), ('horn', (.10, .07, .05)), ('birdbelly', (.55, .47, .38))): plain(nm, c if not dead else tuple(v*.8 for v in c), .45)
    for nm, a_, b_ in (('bird', (.16, .085, .045), (.05, .028, .018)), ('birdwing', (.10, .05, .028), (.028, .017, .012)), ('birdcap', (.20, .07, .03), (.08, .035, .02))): n = N(nm); n.bsdf(Base_Color=n.mix(n.ramp(n.noise(190, 3, .6, (.35, 1, 1)), .42, .58), a_, b_), Roughness=.8)
    if dead:
        emit('mapface', (.70, .86, .92), .55); plain('clockface', (.62, .62, .55), .4)
        emit('lensdim', (1, .55, .2), 5); plain('glassdead', (.12, .13, .12), .2); emit('waterglow', (1., .66, .33), 1.); plain('phonesign', (.03, .05, .09), .5)
    else:
        emit('trough', (1., .72, .43), 40); emit('lens', (1., .86, .62), 9); emit('panel', (1., .93, .8), 9); emit('phonesign', (.02, .10, .42), .55); emit('mapface', (1., .93, .82), 1.5); emit('clockface', (1., .90, .72), 1.3); emit('carlight', (1., .90, .72), 13); emit('doorlamp', (1., .3, .05), 3); emit('headlight', (1., .9, .7), 16); emit('marker', (1., .02, .01), .8); emit('flipdot', (.95, .85, .2), 1.6)
    vault(dead); platforms(dead); mezzanine(dead); phone(dead); site_things(dead); mapcase(dead); tunnel(dead); small_things(dead); pids(6.4, 24., dead); pids(-6.4, 40., dead)
    if dead:
        roof_hole(); island(dead); fl = tree(); birds(); rng = np.random.default_rng(1)
        import animals; animals.swan(); animals.ramp()
        on = np.abs(fl[:, 0]) > 4.3; fl[:, 2] = np.where(on, .012, -.44); fl = fl[on | (rng.random(len(fl)) < 1)]; petals(fl[on], rng, .02, 'petal'); np.save('/tmp/floaters.npy', fl[~on])
    else:
        car(-2.62, 27.2, number='1201'); car(-2.62, 50.5, number='1202')
