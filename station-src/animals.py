"""who lives down here: herons, a duck and her ducklings. bodies are melded blobs, then every feather is laid on by hand (well, by loop).
local frame: +x is where it's facing, z up, feet (or waterline) at z = 0."""
from station import *
V3 = lambda *a: np.array(a, float)
def unit(a): return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)
def ball(c, r, tilt=0., n=28):
    v = []; f = []; m = n//2; ct, st = math.cos(tilt), math.sin(tilt)
    for i in range(m+1):
        p = math.pi*i/m
        for j in range(n): a = 2*math.pi*j/n; x, y, z = -math.cos(p)*r[0], math.sin(p)*math.cos(a)*r[1], math.sin(p)*math.sin(a)*r[2]; v.append((c[0]+x*ct-z*st, c[1]+y, c[2]+x*st+z*ct))
    for i in range(m):
        for j in range(n): f.append((i*n+j, i*n+(j+1) % n, (i+1)*n+(j+1) % n, (i+1)*n+j))
    return v, f
def pipe(pts, rad, n=18):
    pts = np.asarray(pts, float); v = []; f = []; m = len(pts); up = V3(.05, 1, .03)
    for i in range(m):
        d = unit(pts[min(i+1, m-1)]-pts[max(i-1, 0)]); a = unit(np.cross(d, up)); b = np.cross(d, a)
        for k in range(n): t = 2*math.pi*k/n; v.append(tuple(pts[i]+(a*math.cos(t)+b*math.sin(t))*rad[i]))
    for i in range(m-1):
        for k in range(n): f.append((i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k))
    return v, f+[tuple(range(n))[::-1], tuple((m-1)*n+k for k in range(n))]
def spline(P, n=30):
    P = [np.asarray(p, float) for p in P]; Q = [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; out = []
    for t in np.linspace(0, len(P)-1-1e-6, n): i = int(t); u = t-i; a, b, c, d = Q[i:i+4]; out.append(.5*((2*b)+(c-a)*u+(2*a-5*b+4*c-d)*u*u+(3*b-a-3*c+d)*u**3))
    return np.array(out)
def meld(parts, vox, soft=5):
    """lots of closed lumps in, one smooth skin out: points, normals, faces"""
    V, F, o = [], [], 0
    for v, f in parts: V += list(v); F += [tuple(i+o for i in q) for q in f]; o += len(v)
    ob = mesh('meld', V, F, None); r = ob.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = vox; s = ob.modifiers.new('s', 'SMOOTH'); s.iterations = soft; s.factor = .5
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); n = len(me.vertices); co = np.empty(n*3); me.vertices.foreach_get('co', co); no = np.empty(n*3); me.vertices.foreach_get('normal', no); f = [tuple(p.vertices) for p in me.polygons]; e.to_mesh_clear(); bpy.data.objects.remove(ob)
    return co.reshape(-1, 3), no.reshape(-1, 3), f
def painted(name, v, f, col, mat, M, smooth=True):
    """mesh with a colour per point"""
    v = np.asarray(v, float); R3 = np.array(M); w = v@R3[:3, :3].T+R3[:3, 3]
    if isinstance(f, np.ndarray): ob = fast(name, w, f, mat)
    else: ob = mesh(name, w, f, mat, smooth=smooth)
    a = ob.data.attributes.new('tint', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.concatenate([np.clip(col, 0, 1), np.ones((len(v), 1))], 1).astype(np.float32).ravel()); return ob
def mats():
    for nm, r, tr in (('feather', .62, .12), ('skin', .5, 0), ('fluff', .8, .35)):
        if nm in MATS: continue
        n = N(nm); c = n.n('Attribute', _attribute_name='tint').outputs[0]; b = n.n('BsdfPrincipled', Base_Color=c, Roughness=r, Sheen_Weight=.25)
        if tr: t = n.n('BsdfTranslucent', Color=c); mx = n.n('MixShader', i0=tr, i1=b, i2=t); n.t.links.new(mx.outputs[0], n.out.inputs[0])
        else: n.t.links.new(b.outputs[0], n.out.inputs[0])
    if 'eyeball' not in MATS: plain('eyeball', (.004, .004, .004), .04); plain('iris', (.95, .62, .03), .15); plain('bill', (.72, .40, .06), .32, bumpy=.1); plain('billdark', (.09, .07, .05), .35); plain('leg', (.13, .11, .075), .5, bumpy=.5); plain('duckbill', (.55, .24, .05), .35); plain('ducklingbill', (.12, .085, .07), .4)
def feathers(P, Nn, D, L, Wd, C, tip, M, rng, lift=.16, curl=.10, mat='feather'):
    """one per point: P where the quill is, D which way it lies, L length, Wd width, C colour, tip colour multiplier at the end"""
    m = len(P); T = unit(D-(D*Nn).sum(1, keepdims=True)*Nn); T = unit(T+rng.normal(0, .09, (m, 3))); S = unit(np.cross(Nn, T)); L = L[:, None]; Wd = Wd[:, None]; V = []; col = []
    for u, w in ((0, .45), (.35, 1.), (.75, .92), (.96, .42)):
        c = P+T*L*u+Nn*(L*(lift*u-curl*u*u)+.0006); 
        for s in (-1, 1): V.append(c+S*Wd*w*.5*s-Nn*Wd*.07*w); col.append(C*(1+(tip-1)*np.clip((u-.45)/.5, 0, 1)**1.5)[..., :] if not np.isscalar(tip) else C*(1+(tip-1)*max(0, min(1, (u-.45)/.5))**1.5))
    V = np.stack(V, 1); col = np.stack(col, 1); q = np.array([(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)])[None]+np.arange(m)[:, None, None]*8
    return painted('feathers', V.reshape(-1, 3), q.reshape(-1, 4), col.reshape(-1, 3), mat, M)
def sample(v, n, f, k, rng):
    f = np.array([q[:4] if len(q) > 3 else (*q, q[-1]) for q in f]); a = np.linalg.norm(np.cross(v[f[:, 2]]-v[f[:, 0]], v[f[:, 3]]-v[f[:, 1]]), axis=1); i = rng.choice(len(f), k, p=a/a.sum()); w = rng.dirichlet((1, 1, 1, 1), k); return (v[f[i]]*w[..., None]).sum(1), unit((n[f[i]]*w[..., None]).sum(1))

# ---------------------------------------------------------------- the heron
NECK = {   # the S. first point is in the breast, last is the back of the head, then which way the head points (pitch)
    'rest': ([(.08, 0, .76), (.185, 0, .82), (.205, 0, .92), (.115, 0, 1.00), (.085, 0, 1.09), (.125, 0, 1.165)], -.04),
    'tall': ([(.08, 0, .76), (.165, 0, .86), (.165, 0, .99), (.105, 0, 1.11), (.095, 0, 1.23), (.13, 0, 1.32)], .02),
    'hunch': ([(.06, 0, .76), (.17, 0, .79), (.215, 0, .87), (.13, 0, .92), (.095, 0, .97), (.13, 0, 1.03)], -.10),
    'stalk': ([(.08, 0, .74), (.21, 0, .78), (.27, 0, .89), (.25, 0, 1.00), (.32, 0, 1.07), (.40, 0, 1.05)], -.75),
    'strike': ([(.08, 0, .72), (.22, 0, .72), (.35, 0, .64), (.45, 0, .50), (.53, 0, .36), (.585, 0, .255)], -1.10)}
def heron(at, yaw, pose='rest', head=0., look=0., k=1., hat=False, card=False, legs=True, one=False, seed=1, blue=1.):
    """head: turn of the neck and head (rad, + = its left). look: extra pitch"""
    mats(); rng = np.random.default_rng(seed); M = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4); pts, pit = NECK[pose]; pit += look
    ax = np.array(pts[1][:2]); P = []
    for i, p in enumerate(pts): a = head*[0, .05, .2, .45, .7, .8][i]; q = np.array(p); x, y = q[0]-ax[0]*.8, q[1]; P.append((ax[0]*.8+x*math.cos(a)-y*math.sin(a), x*math.sin(a)+y*math.cos(a), q[2]))
    C = spline(P, 40); rad = np.interp(np.linspace(0, 1, 40), (0, .15, .4, .75, 1), (.078, .060, .036, .0265, .024))
    v, n, f = meld([ball((-.045, 0, .715), (.235, .098, .115), .52), ball((.06, 0, .775), (.11, .078, .095), .8), ball((-.22, 0, .60), (.13, .045, .05), .55), pipe(C[:20], rad[:20])]+[ball((.0, s*.052, .60), (.05, .038, .085), .2) for s in (1, -1)], .0065, 4)
    base = V3(.20, .24, .31)*blue; painted('body', v, f, np.repeat(base[None]*.7, len(v), 0), 'skin', M)
    # body plumage
    p, nn = sample(v, n, f, 9000, rng); d = np.repeat(V3(-1, 0, -.62)[None], len(p), 0); front = np.clip((p[:, 0]-.02)/.10, 0, 1)[:, None]; thigh = ((p[:, 2] < .63) & (p[:, 0] > -.08) & (p[:, 0] < .09))[:, None]
    c = base*(1+rng.normal(0, .13, (len(p), 1)))*(1+.25*np.clip((p[:, 2:3]-.7)*4, -1, 1)); belly = np.clip((.66-p[:, 2:3]+p[:, :1]*.55)/.08, 0, 1)*(np.abs(p[:, 1:2]) < .055); streak = (np.sin(p[:, 1:2]*210+np.sin(p[:, 2:3]*38)*1.3)+rng.normal(0, .45, (len(p), 1)) > .55); pale = V3(.62, .60, .56); dark = V3(.03, .032, .038)
    c = c*(1-front)+np.where(streak, dark, pale)*front; c = c*(1-belly)+np.where(streak, dark, pale)*belly; c = np.where(thigh, V3(.30, .13, .06)*(1+rng.normal(0, .15, (len(p), 1))), c); d = np.where(front > .5, V3(-.25, 0, -1.), d); d = np.where(thigh, V3(-.1, 0, -1.), d)
    fs = 1-.45*front[:, 0]; feathers(p, nn, d, rng.uniform(.028, .046, len(p))*fs, rng.uniform(.011, .017, len(p))*fs*fs, c, 1.35, M, rng, .12)
    # wings: coverts in rows, then the long ones, darker, meeting over the tail
    for s in (1, -1):
        def on(u, w): x = .10-.37*u; z = .815-.155*u-.20*w*(1-.35*u); y = s*(.098*math.sqrt(max(.05, 1-(u-.35)**2*1.1))*(1-.25*w)+.014-.055*max(0, u-.55)); return V3(x, y, z)
        rows = []
        for w, len_, wid, m, u0, u1, tint in ((.02, .055, .026, 15, 0, .75, 1.15), (.20, .065, .030, 14, 0, .80, 1.05), (.40, .080, .034, 13, .02, .85, .95), (.60, .110, .036, 12, .05, .88, .85), (.78, .165, .036, 11, .10, .90, .60), (.90, .20, .034, 8, .30, .95, .32)):
            for i in range(m): u = u0+(u1-u0)*(i+.5*(int(w*10) % 2))/m; rows.append((on(u, w)+rng.normal(0, .0015, 3)+V3(0, s*(.012-.010*w), 0), len_*rng.uniform(.92, 1.08), wid, tint*rng.uniform(.88, 1.12), u))
        rows = rows[::-1]; p = np.array([r[0] for r in rows]); nn = unit(np.stack([np.full(len(p), -.05), np.full(len(p), s*1.), np.full(len(p), .45)], 1)); u = np.array([r[4] for r in rows]); d = np.stack([np.full(len(p), -1.), -s*.10*u, np.full(len(p), -.50)], 1)
        feathers(p, nn, d, np.array([r[1] for r in rows]), np.array([r[2] for r in rows]), base*np.array([r[3] for r in rows])[:, None], 1.55, M, rng, .05, .05)
        sh = np.array([(.115+rng.uniform(-.02, .02), s*(.088+rng.uniform(-.008, .006)), .79+rng.uniform(-.045, .035)) for _ in range(40)]); feathers(sh, np.repeat(V3(.3, s, .2)[None], 40, 0)/1.1, np.repeat(V3(-1, 0, -.7)[None], 40, 0), rng.uniform(.04, .06, 40), np.full(40, .02), np.repeat(dark[None], 40, 0), 1., M, rng)
    # loose plumes: breast, back
    def strands(a, d, L, col, m, sag=.02):
        V = []; q = []
        for i in range(m):
            o = a(rng); t = unit(d+rng.normal(0, .12, 3)); l = L*rng.uniform(.6, 1.1); sd = unit(np.cross(t, rng.normal(size=3)))*.0022
            for j in range(6): u = j/5; c = o+t*l*u+V3(0, 0, -sag*u*u); V += [c-sd*(1-u*.8), c+sd*(1-u*.8)]
            b = i*12; q += [(b+2*j, b+2*j+1, b+2*j+3, b+2*j+2) for j in range(5)]
        painted('plume', np.array(V), np.array(q), np.repeat(V3(*col)[None], len(V), 0)*np.repeat(rng.uniform(.75, 1.2, m), 12)[:, None], 'feather', M)
    strands(lambda r: V3(.15, 0, .79)+r.normal(0, 1, 3)*(.014, .022, .03), V3(.10, 0, -1), .20, (.50, .51, .52), 90); strands(lambda r: V3(-.10, r.uniform(-.05, .05), .80), V3(-1, 0, -.62), .24, (.38, .42, .47), 70, .05)
    # neck: small feathers, white down the front with a broken black line
    vn, nn_, fn = meld([pipe(C[8:], rad[8:])], .005, 2); painted('neck', vn, fn, np.repeat(V3(.40, .37, .36)[None], len(vn), 0), 'skin', M); p, nn = sample(vn, nn_, fn, 3800, rng); j = np.argmin(((p[:, None]-C[None])**2).sum(-1), 1); tan = -unit(np.gradient(C, axis=0))[j]
    ha = head*np.interp(j/39, (0, .25, .5, .8, 1), (0, .08, .3, .7, .85)); fw = np.stack([np.cos(ha), np.sin(ha), np.zeros(len(p))], 1); fr = (nn*fw).sum(1); T_ = tan; und = np.where(T_[:, 2] > -.35, -nn[:, 2], fr); wh = und > .55; line = wh & (np.abs((nn*np.stack([-np.sin(ha), np.cos(ha), 0*ha], 1)).sum(1)) < .42) & (rng.random(len(p)) < .62)
    c = np.where(wh[:, None], V3(.78, .76, .72), V3(.35, .31, .31)*(1+rng.normal(0, .12, (len(p), 1)))); c = np.where(line[:, None], dark, c); feathers(p, nn, tan, rng.uniform(.016, .026, len(p)), rng.uniform(.006, .009, len(p)), c, 1.1, M, rng, .10, .08)
    # head
    H_ = M @ Matrix.Translation(C[-1]) @ Matrix.Rotation(head, 4, 'Z') @ Matrix.Rotation(-pit, 4, 'Y'); vh, nh, fh = meld([ball((.028, 0, .006), (.056, .0235, .027)), ball((.062, 0, .000), (.034, .017, .019)), ball((-.002, 0, -.004), (.034, .024, .026))], .0028, 3); painted('head', vh, fh, np.repeat(V3(.8, .78, .75)[None], len(vh), 0), 'skin', H_)
    p, nn = sample(vh, nh, fh, 1500, rng); p, nn = p[p[:, 0] < .078], nn[p[:, 0] < .078]; crown = (p[:, 2] > .0135) & (np.abs(p[:, 1]) > .0075) | (p[:, 2] > .012) & (p[:, 0] < .012); c = np.where(crown[:, None], V3(.012, .013, .02), V3(.82, .80, .77)); feathers(p, nn, np.repeat(V3(-1, 0, -.1)[None], len(p), 0), rng.uniform(.010, .018, len(p)), rng.uniform(.004, .006, len(p)), c, 1., H_, rng, .06, .05)
    V = []; q = []
    for i in range(14):   # the crest
        s = (-1)**i; o = V3(-.012, s*.013, .016); 
        for t in np.linspace(0, 1, 9): cc = o+V3(-.17*t*(.6+.4*(i % 5)/4), s*.004*(i % 4)*t, -.018*t-.055*t*t); V += [cc-V3(0, .0016*(1-t), .0016*(1-t)), cc+V3(0, .0016*(1-t), .0016*(1-t))]
        q += [(i*18+2*j, i*18+2*j+1, i*18+2*j+3, i*18+2*j+2) for j in range(8)]
    painted('crest', np.array(V), np.array(q), np.repeat(V3(.012, .013, .02)[None], len(V), 0), 'feather', H_)
    for z0, z1, r0, mt in ((.0035, -.001, .0125, 'billdark'), (-.0045, -.0025, .0115, 'bill')):
        L = .158; prof = [(0, 1.), (.15, .86), (.5, .52), (.85, .20), (1., .03)]; vv, ff = pipe([(.070+L*t, 0, z0+(z1-z0)*t) for t, _ in prof], [r0*w for _, w in prof], 14); vv = [(x, y*.8, z) for x, y, z in vv]; mesh('bill', [tuple(H_ @ Vector(q_)) for q_ in vv], ff, mt, smooth=True)
    for s in (1, -1):
        E_ = H_ @ Matrix.Translation((.056, s*.0172, .0065)) @ Matrix.Rotation(-s*math.pi/2+s*.22, 4, 'X'); lathe([(.0072, -.002), (.0066, .0012), (.004, .0026), (0, .003)], (0, 0, 0), 'iris', 24).matrix_world = E_; lathe([(.0036, .0026), (.002, .0036), (0, .0039)], (0, 0, 0), 'eyeball', 20).matrix_world = E_
    if card: box(-.028, .028, -.0006, .0006, -.045, .045, 'farecard', .0003, M=H_ @ Matrix.Translation((.205, 0, -.035)) @ Matrix.Rotation(.25, 4, 'Y'), proxy=False)
    if hat:
        T = H_ @ Matrix.Translation((.018, 0, .024)) @ Matrix.Rotation(-.10, 4, 'Y') @ Matrix.Scale(.62, 4); o = lathe([(0, .098), (.03, .097), (.058, .085), (.070, .055), (.073, .01), (.076, .003), (.100, .001), (.112, .010), (.114, .014), (.110, .013), (.098, .006), (.072, .008)], (0, 0, 0), 'hatfelt', 48); o.matrix_world = T; lathe([(.0745, .006), (.0748, .030), (.0725, .030)], (0, 0, 0), 'black', 48).matrix_world = T
    if legs:
        for s in (1, -1):
            up = one and s > 0; pts = [(.005, s*.05, .57), (-.045, s*.05, .315), (.0, s*.05, .02)] if not up else [(.005, s*.05, .57), (.10, s*.045, .46), (.0, s*.042, .40)]; tb = lambda q, r, m='leg': mesh('leg', [tuple(M @ Vector(a)) for a in q[0]], q[1], m, smooth=True)
            tb(pipe(spline(pts, 13)[:], [.0125, .0095, .008, .0075, .0078, .0095, .0118, .0095, .0072, .0068, .0066, .0070, .0085]), 0)
            if not up:
                for a, L in ((-.42, .085), (0, .10), (.45, .085), (math.pi-.12, .055)): e = V3(math.cos(a), math.sin(a), 0); o = V3(0, s*.05, .011); tb(pipe([o, o+e*L*.4+V3(0, 0, .003), o+e*L*.75-V3(0, 0, .003), o+e*L-V3(0, 0, .009)], [.0062, .005, .0045, .0015], 8), 0)

# ---------------------------------------------------------------- ducks (z = 0 is the waterline)
def fuzz(v, n, f, k, L, W_, col, M, rng, D, mat='fluff', lift=.55):
    p, nn = sample(v, n, f, k, rng); c = col(p)*(1+rng.normal(0, .12, (k, 1))); d = np.repeat(V3(*D)[None], k, 0)+rng.normal(0, .35, (k, 3)); return feathers(p, nn, d, rng.uniform(.6, 1.2, k)*L, np.full(k, W_), c, 1.25, M, rng, lift, .15, mat)
def duck(at, yaw, k=1., head=0., seed=2):
    """a mallard hen"""
    mats(); rng = np.random.default_rng(seed); M = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4)
    v, n, f = meld([ball((-.02, 0, .045), (.20, .105, .088), .05), ball((.10, 0, .055), (.10, .088, .085), .3), ball((-.20, 0, .085), (.10, .055, .028), .28), pipe(spline([(.10, 0, .07), (.155, 0, .13), (.150, 0, .19)], 9), np.linspace(.058, .040, 9))], .007, 4); painted('duck', v, f, np.repeat(V3(.16, .10, .055)[None], len(v), 0), 'skin', M)
    def col(p): b = np.where(np.sin(p[:, :1]*150+np.sin(p[:, 1:2]*60+p[:, 2:3]*90)*2)+rng.normal(0, .7, (len(p), 1)) > .1, V3(.050, .030, .018), V3(.20, .125, .068)); return np.where(p[:, 2:3] < .02, b*1.25, b)
    p, nn = sample(v, n, f, 15000, rng); fs = np.interp(p[:, 0], (-.2, .02, .16), (1., .8, .42)); d = np.where(p[:, :1] > .09, V3(-.55, 0, -1.), V3(-1, 0, .05)); feathers(p, nn, d, rng.uniform(.020, .032, len(p))*fs, rng.uniform(.008, .012, len(p))*fs, col(p), 2.4, M, rng, .09, .08)
    for s in (1, -1):
        rows = [(V3(.07-.030*i, s*(.098-.004*max(0, i-3)), .100-.016*j-.003*i), .06+.022*j, .028, i, j) for j in range(4) for i in range(7)][::-1]; p = np.array([r[0] for r in rows]); c = np.array([V3(.10, .065, .038) if r[4] < 3 else (V3(.02, .06, .32) if r[3] in (2, 3, 4) else V3(.07, .05, .035)) for r in rows]); feathers(p, np.repeat(unit(V3(0, s, .7))[None], len(p), 0), np.repeat(V3(-1, -s*.12, .06)[None], len(p), 0), np.array([r[1] for r in rows]), np.array([r[2] for r in rows]), c, 2.2, M, rng, .07, .05)
    H_ = M @ Matrix.Translation((.158, 0, .225)) @ Matrix.Rotation(head, 4, 'Z'); vh, nh, fh = meld([ball((0, 0, 0), (.052, .038, .042)), ball((.030, 0, -.008), (.034, .027, .028)), ball((-.012, 0, -.030), (.040, .038, .036))], .0045, 3); painted('dhead', vh, fh, np.repeat(V3(.22, .14, .08)[None], len(vh), 0), 'skin', H_)
    p, nn = sample(vh, nh, fh, 5000, rng); eye = (np.abs(p[:, 2]-.006) < .006); cap = p[:, 2] > .022; c = np.where((eye | cap)[:, None], V3(.045, .028, .018), V3(.36, .24, .14)); feathers(p, nn, np.repeat(V3(-1, 0, -.25)[None], len(p), 0), rng.uniform(.008, .013, len(p)), np.full(len(p), .0032), c, 1.2, H_, rng, .06, .06)
    bill(H_, .056, -.010, .062, .0195, 'duckbill')
    for s in (1, -1): o = lathe([(.0078, -.003), (.0066, .003), (0, .0056)], (0, 0, 0), 'eyeball', 20); o.matrix_world = H_ @ Matrix.Translation((.022, s*.0362, .009)) @ Matrix.Rotation(-s*math.pi/2+s*.2, 4, 'X')
def bill(H_, x0, z0, L, w, mat):
    for zz, h in ((.0035, 1.), (-.0045, -.6)):
        v = []; f = []; m = 9; n = 12
        for i in range(m):
            t = i/(m-1); hw = w*(.80-.22*math.sin(t*math.pi*.9)+.42*t)*math.sqrt(max(0, 1-max(0, (t-.72)/.28)**2.4)+.002); hh = w*(.95-.75*t**.7)*.62
            for j in range(n): a = math.pi*j/(n-1); v.append((x0+L*t, math.cos(a)*hw, z0+zz-.010*t+.006*t*t+h*math.sin(a)*hh*(.35 if h < 0 else 1)))
        f = [(i*n+j, i*n+j+1, (i+1)*n+j+1, (i+1)*n+j) for i in range(m-1) for j in range(n-1)]+[(i*n+n-1, i*n, (i+1)*n, (i+1)*n+n-1) for i in range(m-1)]; mesh('bill', [tuple(H_ @ Vector(q)) for q in v], f, mat, smooth=True)
def duckling(at, yaw, k=1., head=0., seed=3):
    mats(); rng = np.random.default_rng(seed); M = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4)
    v, n, f = meld([ball((-.005, 0, .020), (.060, .040, .036), .12), ball((.028, 0, .032), (.032, .032, .032)), ball((-.056, 0, .040), (.022, .016, .012), .5)], .0035, 4); yel, brn = V3(.86, .58, .13), V3(.13, .075, .035)
    painted('dl', v, f, np.repeat(yel[None]*.6, len(v), 0), 'skin', M)
    def col(p): return np.where(((p[:, 2] > .034) & (p[:, 0] < .032) & ~((np.abs(p[:, 0]+.004) < .010) & (np.abs(p[:, 1]) > .018)))[:, None], brn, yel)
    fuzz(v, n, f, 22000, .010, .0007, col, M, rng, (-1, 0, .1))
    H_ = M @ Matrix.Translation((.046, 0, .078)) @ Matrix.Rotation(head, 4, 'Z'); vh, nh, fh = meld([ball((0, 0, 0), (.029, .0255, .0265)), ball((.012, 0, -.005), (.022, .020, .020))], .0028, 3); painted('dlh', vh, fh, np.repeat(yel[None]*.6, len(vh), 0), 'skin', H_)
    def hc(p): return np.where(((p[:, 2] > .013) & (np.abs(p[:, 1]) < .019) | (np.abs(p[:, 2]-.004-.05*np.clip(-p[:, 0], 0, 1)) < .0028) & (np.abs(p[:, 1]) > .012))[:, None], brn, yel)
    fuzz(vh, nh, fh, 15000, .0065, .0006, hc, H_, rng, (-1, 0, .1)); bill(H_, .027, -.006, .020, .0085, 'ducklingbill')
    for s in (1, -1): o = lathe([(.0052, -.004), (.0046, .0022), (.0026, .0040), (0, .0046)], (0, 0, 0), 'eyeball', 20); o.matrix_world = H_ @ Matrix.Translation((.0135, s*.0248, .005)) @ Matrix.Rotation(-s*math.pi/2+s*.3, 4, 'X')

# ---------------------------------------------------------------- things they brought
def briefcase(at, yaw, k=1.):
    M = Matrix.Translation(at) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(k, 4); B = lambda *a, **q: box(*a, M=M, proxy=False, **q)
    B(-.165, .165, -.042, .042, 0, .235, 'leather', bevel=.012); B(-.168, .168, -.0445, .0445, .118, .124, 'strap', bevel=.001)
    for x in (-.10, .10): B(x-.016, x+.016, -.047, .047, .108, .136, 'brass', bevel=.003)
    for a in (-1, 1):
        for z in (.0, .21): B(*sorted((a*.140, a*.1675)), -.0445, .0445, z-.001*(z == 0), z+.0255, 'brass', bevel=.005)
    tube([tuple(M @ Vector(p)) for p in ((-.055, 0, .232), (-.05, 0, .262), (-.03, 0, .272), (.03, 0, .272), (.05, 0, .262), (.055, 0, .232))], .0085*k, 'strap', 10)

# ---------------------------------------------------------------- a tidal basin swan boat, some way from the tidal basin
SWAN = (-2.75, 30.2, .16)      # x, y, heading (bow swings off +y)
def swan_mats():
    n = N('fibreglass'); z = n.n('SeparateXYZ', Vector=n.geo.outputs['Position']).outputs[2]; g = n.noise(3.2, 7, .65); st = n.noise(2.4, 5, .6, (3.5, 3.5, .35))
    c = n.mix(n.ramp(st, .50, .72, 0, .55), (.80, .79, .74), (.36, .34, .26)); c = n.mix(n.math('MULTIPLY', n.ramp(z, W+.30, W+.02), n.ramp(g, .30, .55)), c, (.06, .085, .03)); n.bsdf(Base_Color=c, Roughness=n.ramp(st, .4, .7, .22, .55), Coat_Weight=.35, Coat_Roughness=.12)
    plain('swanbill', (.86, .25, .03), .3, bumpy=.05); plain('swanseat', (.05, .22, .40), .4, bumpy=.15); plain('rope', (.42, .34, .20), .9, bumpy=.8); plain('swanblue', (.02, .10, .30), .35)
def swan(at=SWAN):
    mats(); swan_mats(); M = Matrix.Translation((at[0], at[1], W)) @ Matrix.Rotation(math.pi/2+at[2], 4, 'Z')      # local +x = bow
    def lump(name, parts, vox, soft, mat, cut=None):
        v, n, f = meld(parts, vox, soft); ob = mesh(name, [tuple(M @ Vector(p)) for p in v], f, mat, True, smooth=True)
        if cut:
            c = box(*cut, None, .10, proxy=False, M=M); b = ob.modifiers.new('b', 'BOOLEAN'); b.object = c; b.operation = 'DIFFERENCE'; b.solver = 'EXACT'; c.hide_render = True; c.display_type = 'WIRE'; ob.modifiers.new('w', 'WEIGHTED_NORMAL')
        return ob
    # hull and body: one big moulded bathtub with a tail
    lump('swanhull', [ball((0, 0, .10), (1.30, .66, .42)), ball((.55, 0, .16), (.74, .54, .40), .1), ball((-.95, 0, .42), (.62, .40, .20), -.42), ball((-1.30, 0, .66), (.34, .22, .10), -.62)], .022, 6, 'fibreglass', (-.72, .62, -.44, .44, .06, 1.6))
    for s in (1, -1):    # wings pressed into the sides, three feathers deep
        for i, (x, z, L, h, t) in enumerate(((-.10, .36, .82, .235, .16), (-.34, .30, .72, .18, .20), (-.56, .25, .60, .13, .26))): lump('swanwing', [ball((x, s*(.585+.035*i), z), (L, .070, h), -t)], .018, 3, 'fibreglass')
    # neck and head
    P = spline([(.86, 0, .30), (1.06, 0, .62), (1.02, 0, .98), (.84, 0, 1.28), (.80, 0, 1.56), (.95, 0, 1.76), (1.10, 0, 1.78)], 40); lump('swanneck', [pipe(P, np.interp(np.linspace(0, 1, 40), (0, .18, .5, .85, 1), (.27, .175, .118, .100, .10)), 26), ball((1.13, 0, 1.77), (.175, .112, .118), -.12)], .016, 4, 'fibreglass')
    H_ = M @ Matrix.Translation((1.25, 0, 1.735)) @ Matrix.Rotation(.22, 4, 'Y'); v, f = pipe([(0, 0, 0), (.08, 0, .004), (.20, 0, -.004), (.285, 0, -.012), (.31, 0, -.018)], [.074, .068, .056, .042, .012], 22); mesh('swanbill', [tuple(H_ @ Vector((x, y*1.05, z*(.8 if z > 0 else .6)))) for x, y, z in v], f, 'swanbill', True, smooth=True)
    v, n, f = meld([ball((.030, 0, .055), (.055, .040, .038)), ball((-.01, .055, .01), (.05, .035, .042)), ball((-.01, -.055, .01), (.05, .035, .042))], .007, 3); mesh('mask', [tuple(H_ @ Vector(p)) for p in v], f, 'black', smooth=True)
    for s in (1, -1): o = lathe([(.026, -.004), (.021, .010), (0, .016)], (0, 0, 0), 'eyeball', 24); o.matrix_world = M @ Matrix.Translation((1.165, s*.103, 1.815)) @ Matrix.Rotation(-s*math.pi/2+s*.25, 4, 'X')
    # inside: two seats, pedals, a wheel
    B = lambda *a, **q: box(*a, M=M, proxy=False, **q)
    for s in (1, -1): B(-.62, -.16, *sorted((s*.03, s*.40)), .12, .26, 'swanseat', bevel=.05); B(-.70, -.58, *sorted((s*.03, s*.40)), .16, .74, 'swanseat', bevel=.05); T_ = lambda *q: tube([tuple(M @ Vector(p)) for p in q], .012, 'chrome', 10); T_((.40, s*.08, .22), (.40, s*.34, .22)); [B(.36+.10*a, .42+.10*a, *sorted((s*(.10+.12*(a > 0)), s*(.20+.12*(a > 0)))), .20+.06*a, .225+.06*a, 'rubber', bevel=.006) for a in (-1, 1)]
    tube([tuple(M @ Vector(p)) for p in ((.34, 0, .10), (.16, 0, .56))], .016, 'chrome', 12); tube([tuple(M @ Vector((.155+.055*math.sin(a), .13*math.cos(a), .575+.12*math.sin(a)))) for a in np.linspace(0, 2*math.pi, 33)], .013, 'rubber', 10)
    for s in (1, -1):
        o = text('7', (0, 0, 0), .30, (0, 0, 0), 'swanblue', 'CENTER', .004); o.matrix_world = M @ Matrix.Translation((.64, s*.535, .30)) @ Matrix.Rotation(s*-.30, 4, 'Z') @ Matrix.Rotation(math.pi if s > 0 else 0, 4, 'Z') @ Matrix.Rotation(math.pi/2+(.12 if s < 0 else .12), 4, 'X')
    # tied to the platform with somebody's bike rope
    a, b = M @ Vector((.98, .16, .55)), Vector((-4.42, 32.2, .03)); tube([tuple(a.lerp(b, t)-Vector((0, 0, .34*math.sin(t*math.pi)))) for t in np.linspace(0, 1, 24)], .013, 'rope', 8); lathe([(0, .10), (.035, .10), (.06, .085), (.05, .06), (.03, .04), (.03, .015), (.07, .01), (.07, 0)], (-4.46, 32.2, .004), 'steel', 24)
    return M

# ---------------------------------------------------------------- the duck ramp. dc has built these before
RAMP = (3.98, 31.2)
def ramp():
    n = N('ply'); w = n.noise(8, 7, .7, (5, .5, 5)); n.bsdf(Base_Color=n.mix(n.ramp(n.noise(2.1, 6, .7), .45, .65, 0, .7), n.mix(n.ramp(w, .35, .7), (.40, .27, .14), (.25, .155, .075)), (.10, .11, .05)), Roughness=.7, Normal=n.bump(w, .3, .004))
    plain('signbrown', (.060, .030, .018), .4)
    x, y = RAMP; L = 1.75; z0, z1 = W-.10, .012; tilt = math.atan2(z1-z0, L); M = Matrix.Translation((x, y, z0)) @ Matrix.Rotation(tilt, 4, 'X'); H = math.hypot(L, z1-z0)
    for i in range(3): box(-.255+i*.172, -.090+i*.172, 0, H, -.022, 0, 'ply', .003, M=M, proxy=i == 1)
    for k in range(9): box(-.25, .25, .10+k*.195, .13+k*.195, 0, .016, 'ply', .003, M=M, proxy=False)
    for s in (-.27, .27): box(s-.012, s+.012, 0, H, -.03, .035, 'ply', .003, M=M, proxy=False)
    box(x-.27, x+.42, y+L-.01, y+L+.42, -.02, .014, 'ply', .003, proxy=False); box(x-.2, x-.13, y+L-.12, y+L-.05, -3.2, -.05, 'ply', .004, proxy=False)
    # its sign: brown, white bird, arrow
    S_ = Matrix.Translation((x+.62, y+L+.18, .0)) @ Matrix.Rotation(-.38, 4, 'Z'); box(-.016, .016, -.016, .016, 0, .98, 'steel', .003, M=S_, proxy=False); lathe([(0, .02), (.10, .018), (.11, 0)], (x+.62, y+L+.18, .002), 'steel', 28); box(-.21, .21, -.030, -.017, .66, 1.12, 'signbrown', .004, M=S_); box(-.197, .197, -.0315, -.0295, .673, .677, 'white', 0, M=S_, proxy=False); box(-.197, .197, -.0315, -.0295, 1.103, 1.107, 'white', 0, M=S_, proxy=False)
    F = S_ @ Matrix.Translation((0, -.0315, .92)) @ Matrix.Rotation(math.pi/2, 4, 'X'); big = [(-.150, .030), (-.128, .012), (-.095, -.030), (-.045, -.058), (.020, -.060), (.070, -.040), (.092, 0), (.084, .034), (.088, .052), (.112, .050), (.146, .056), (.142, .068), (.112, .078), (.096, .100), (.066, .108), (.040, .092), (.036, .062), (.046, .036), (.028, .018), (-.030, .024), (-.090, .026)]
    plate([[tuple(p) for p in spline(big+big[:1], 90)[:, :2]] if False else big], .002, 'white', F); sm = lambda k, ox, oy: [(a*k+ox, b*k+oy) for a, b in big]; plate([sm(.36, -.118, -.112)], .002, 'white', F); plate([sm(.36, -.010, -.112)], .002, 'white', F)
    plate([[(.075, -.090), (.105, -.090), (.105, -.128), (.128, -.128), (.090, -.172), (.052, -.128), (.075, -.128)]], .002, 'white', F); t = text('DUCKS', (0, 0, 0), .062, (0, 0, 0), 'white', 'CENTER', .001); t.matrix_world = F @ Matrix.Translation((0, .148, 0))
def extra_mats():
    if 'swanbill' not in MATS: plain('swanbill', (.86, .25, .03), .3, bumpy=.05)
    for nm, c, r in (('farecard', (.02, .12, .42), .3), ('hatfelt', (.05, .035, .028), .8)):
        if nm not in MATS: plain(nm, c, r, bumpy=.3)
    for nm, c in (('strap', (.05, .018, .010)),):
        if nm not in MATS: plain(nm, c, .45)

BLK, WHT = V3(.016, .013, .012), V3(.80, .78, .72)
def _w(c, m, v): return np.where(np.asarray(m)[:, None], v, c)
def _plain(p, v): return np.repeat(V3(*v)[None], len(p), 0)
# every species: colour of the body (p, normal, noise), of the head (p, a = distance from the middle), of a wing row j / column i, the tail, the bill
def _wt_body(p, n, r): st = np.sin(p[:, 1]*620+np.sin(p[:, 0]*120)*1.4)+r > .35; return _w(_w(_plain(p, (.62, .58, .52)), p[:, 0] > .012, V3(.30, .28, .27)), n[:, 2] > .05, np.where(st[:, None], V3(.045, .024, .014), V3(.27, .13, .055)))
def _wt_head(p, a):
    c = _plain(p, (.30, .28, .27)); top = p[:, 2] > .008; c = _w(c, top & (a < .0032), WHT*.9); c = _w(c, top & (a >= .0032) & (a < .0100), BLK); c = _w(c, (p[:, 2] > .0045) & (a >= .0100) & (p[:, 2] < .0135), WHT); c = _w(c, (np.abs(p[:, 2]-.0025) < .0022) & (p[:, 0] < .012) & (a > .010), BLK); c = _w(c, (p[:, 0] > .0125) & (p[:, 2] > .0035) & (a > .006), V3(.90, .62, .04)); return _w(c, (p[:, 2] < -.0055) & (p[:, 0] > .001) & (p[:, 2] > -.019), WHT)
def _ca_head(p, a): return _w(_plain(p, (.72, .018, .012)), (p[:, 0] > .013) & (p[:, 2] < .007) & (p[:, 2] > -.017), BLK)
def _bj_head(p, a): c = _w(_plain(p, (.62, .62, .62)), p[:, 2] > .007, V3(.045, .15, .52)); c = _w(c, (np.abs(p[:, 2]-.003) < .0020) & (a > .008), BLK); return _w(c, (p[:, 2] < -.0165) | (p[:, 0] < -.0195) & (p[:, 2] < .006), BLK)
def _gf_head(p, a): return _w(_plain(p, (.93, .66, .015)), (p[:, 2] > .0085) & (p[:, 0] > -.004), BLK)
def _cd_head(p, a): c = _w(_plain(p, (.80, .79, .76)), p[:, 2] > .0035, BLK); return _w(c, (p[:, 2] < -.0105) & (p[:, 0] > -.014), BLK)
def _ro_head(p, a): c = _plain(p, (.040, .038, .042)); c = _w(c, (np.hypot(p[:, 0]-.0125, p[:, 2]-.003) < .0072) & (np.hypot(p[:, 0]-.0125, p[:, 2]-.003) > .0050) & (a > .012), WHT); return _w(c, (p[:, 2] < -.012) & (p[:, 0] > .004) & (np.sin(p[:, 1]*900) > 0), WHT)
KIND = {
    'whitethroat': dict(body=_wt_body, head=_wt_head, wing=lambda i, j: V3(.17, .080, .036)*(1-.18*j), tail=(.10, .06, .035), bill='billdark', k=1.),
    'cardinal': dict(body=lambda p, n, r: _w(_plain(p, (.68, .020, .014)), n[:, 2] > .35, V3(.42, .022, .018)), head=_ca_head, wing=lambda i, j: V3(.46, .020, .016)*(1-.16*j), tail=(.48, .016, .012), bill='swanbill', crest=(.70, .018, .012), fat=1.45, k=1.22, tl=1.5),
    'bluejay': dict(body=lambda p, n, r: _w(_w(_plain(p, (.64, .64, .65)), n[:, 2] > .05, V3(.075, .18, .50)), (p[:, 0] > .038) & (n[:, 2] < .4) & (p[:, 0] < .046), BLK), head=_bj_head, wing=lambda i, j: (WHT if (j == 1 and i > 1) or (j == 3 and i > 5) else V3(.030, .12, .55) if (i+j) % 2 else V3(.022, .06, .30)), tail=(.030, .13, .55), bill='billdark', crest=(.06, .17, .52), fat=1.15, k=1.42, tl=1.55),
    'goldfinch': dict(body=lambda p, n, r: _plain(p, (.95, .68, .015)), head=_gf_head, wing=lambda i, j: (WHT if j == 1 and i > 1 else BLK*1.4), tail=(.016, .013, .012), bill='duckbill', k=.90, tl=.9),
    'chickadee': dict(body=lambda p, n, r: _w(_w(_plain(p, (.66, .62, .55)), np.abs(n[:, 1]) > .55, V3(.55, .40, .25)), n[:, 2] > .15, V3(.25, .26, .27)), head=_cd_head, wing=lambda i, j: V3(.17, .18, .20)*(1.9 if j == 2 and i > 2 else 1-.12*j), tail=(.13, .14, .16), bill='billdark', fat=.8, k=.90, big=1.12),
    'robin': dict(body=lambda p, n, r: _w(_w(_plain(p, (.62, .19, .035)), n[:, 2] > .10, V3(.115, .110, .112)), (p[:, 0] < -.034) & (n[:, 2] < .1), WHT), head=_ro_head, wing=lambda i, j: V3(.105, .10, .102)*(1-.12*j), tail=(.05, .048, .05), bill='bill', k=1.32, tl=1.2)}
def songbird(kind, at, yaw, k=1.25, head=0., look=0., sing=False, bag=False, seed=4, turn=0.):
    """at: where its feet are. look: + = up. sing: beak open, throat out"""
    K = KIND[kind]; mats(); extra_mats(); rng = np.random.default_rng(seed); k = k*K['k']; M = Matrix.Translation(at) @ Matrix.Rotation(yaw+turn, 4, 'Z') @ Matrix.Scale(k, 4); up = M @ Matrix.Translation((0, 0, .062)) @ Matrix.Rotation(-.72 if sing else -.62, 4, 'Y')
    v, n, f = meld([ball((0, 0, 0), (.052, .034, .036)), ball((.022, 0, -.004), (.034, .032, .033)), ball((-.050, 0, .004), (.028, .014, .011))], .0036, 4); painted('sp', v, f, K['body'](v, n, np.zeros(len(v)))*.7, 'skin', up)
    p, nn = sample(v, n, f, 7000, rng); c = K['body'](p, nn, rng.normal(0, .3, len(p)))*(1+rng.normal(0, .07, (len(p), 1))); feathers(p, nn, np.repeat(V3(-1, 0, 0)[None], len(p), 0), rng.uniform(.008, .014, len(p)), rng.uniform(.0030, .0048, len(p)), c, 1.2, up, rng, .10, .08)
    for s in (1, -1):
        rows = [(V3(.020-.0085*i, s*(.0335-.0012*max(0, i-4)), .010-.0055*j), .020+.011*j, i, j) for j in range(4) for i in range(8)][::-1]; q = np.array([r[0] for r in rows]); feathers(q, np.repeat(unit(V3(0, s, .55))[None], len(q), 0), np.repeat(V3(-1, -s*.10, -.02)[None], len(q), 0), np.array([r[1] for r in rows]), np.full(len(q), .0095), np.array([K['wing'](r[2], r[3]) for r in rows]), 1.7, up, rng, .06, .05)
    q = np.array([V3(-.060, .004*(i-2.5), .006) for i in range(6)]); feathers(q, np.repeat(V3(0, 0, 1)[None], 6, 0), np.array([V3(-1, .05*(i-2.5), 0) for i in range(6)]), np.full(6, .060*K.get('tl', 1.)), np.full(6, .009), np.repeat(V3(*K['tail'])[None], 6, 0), 1.2, up, rng, .02, .02)
    H_ = M @ Matrix.Translation((.036, 0, .112)) @ Matrix.Rotation(head, 4, 'Z') @ Matrix.Rotation(-look-(.45 if sing else 0), 4, 'Y') @ Matrix.Scale(K.get('big', 1.), 4); vh, nh, fh = meld([ball((0, 0, 0), (.025, .0215, .0215)), ball((-.010, 0, -.014), (.024, .023, .020))]+([ball((.012, 0, -.015), (.014, .014, .012))] if sing else []), .0026, 3); painted('sph', vh, fh, K['head'](vh, np.abs(vh[:, 1]))*.7, 'skin', H_)
    p, nn = sample(vh, nh, fh, 4600, rng); feathers(p, nn, np.repeat(V3(-1, 0, -.15)[None], len(p), 0), rng.uniform(.0045, .0075, len(p)), np.full(len(p), .0021), K['head'](p, np.abs(p[:, 1]))*(1+rng.normal(0, .07, (len(p), 1))), 1.1, H_, rng, .08, .06)
    if 'crest' in K:
        m = 150; q = np.stack([rng.uniform(-.016, .012, m), rng.normal(0, .0045, m), np.zeros(m)], 1); q[:, 2] = .0205-.18*np.abs(q[:, 0]+.002)*np.abs(q[:, 0]+.002)*60; feathers(q, np.repeat(V3(.75, 0, .65)[None], m, 0), np.stack([np.full(m, -.90), -q[:, 1]*50, np.full(m, .52)], 1), rng.uniform(.013, .023, m)*np.interp(q[:, 0], (-.016, .012), (1.15, .8)), np.full(m, .0046), np.repeat(V3(*K['crest'])[None], m, 0)*(1+rng.normal(0, .08, (m, 1))), 1., H_, rng, .05, .02)
    ft = K.get('fat', 1.); gape = .42 if sing else .0
    for z0, r0, a in ((.0006, .0058, -.05), (-.0026, .0046, .12+gape)): vv, ff = pipe([(0, 0, 0), (.0045, 0, 0), (.0095, 0, -.0004), (.0140, 0, -.0012)], [r0*ft, r0*.82*ft, r0*.42*ft, .0004], 14); T = H_ @ Matrix.Translation((.0215, 0, z0)) @ Matrix.Rotation(a, 4, 'Y'); mesh('bill', [tuple(T @ Vector((x, y*.85, z*(.9 if a < 0 else .6)))) for x, y, z in vv], ff, K['bill'], smooth=True)
    for s in (1, -1):
        o = lathe([(.0038, -.002), (.0034, .0016), (.0018, .0028), (0, .0031)], (0, 0, 0), 'eyeball', 18); o.matrix_world = H_ @ Matrix.Translation((.0125, s*.0194, .0030)) @ Matrix.Rotation(-s*math.pi/2+s*.25, 4, 'X')
        L = lambda pts, r, m: (lambda q: mesh('leg', [tuple(M @ Vector(a)) for a in q[0]], q[1], 'billdark', smooth=True))(pipe(pts, r, m)); L([(-.004, s*.012, .040), (-.010, s*.013, .020), (.0, s*.013, .002)], [.0022, .0014, .0014], 8)
        for a in (-.4, 0, .4, math.pi): L([(0, s*.013, .002), (.016*math.cos(a), s*.013+.016*math.sin(a), .0008)], [.0013, .0007], 6)
    if bag: briefcase(tuple(M @ Vector((.030, .058, 0))), yaw+.25, .20*k)
