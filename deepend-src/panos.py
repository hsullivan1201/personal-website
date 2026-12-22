"""render every 360. usage: panos.py <world> <outdir> <eye width> <eye spp> <mirror width> <mirror spp>
eye = standing there. mirror = the same spot seen from as far below the water as you are above it: that's what the *other* world's water reflects."""
import sys; from render import *
wd, out = sys.argv[1:3]; ew, es, mw, ms = map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True)
EV = {'dead': .6, 'live': .9, 'ride': .8}[wd]
build(wd); lights(wd)
V, F, o = [], [], 0
for v, f in PROXY: V.append(v); F.append(f+o); o += len(v)
V = np.concatenate(V); F = np.concatenate(F); q = np.round(V*300).astype(np.int64); assert abs(q).max() < 32768, 'geometry past 109 m does not fit in 16 bits'; u, inv = np.unique(q, axis=0, return_inverse=True); F = inv.reshape(-1)[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
with open(f'{out}/{wd}.geo', 'wb') as fh: np.array([len(u), len(F)], np.uint32).tofile(fh); u.astype(np.int16).tofile(fh); (b'' if len(u) % 2 == 0 else fh.write(b'\0\0')); F.astype(np.uint32).tofile(fh)
print(wd, 'proxy', len(u), len(F), flush=True)
jobs = []
if wd == 'ride': jobs = [('ride', 0), ('ride', 1)]
else:
    names = ['mezz', 'edge', 'bench', 'foot', 'phone']
    jobs = [(n, 0) for n in names]+[(n, 1) for n in names]
    jobs.append(('water', 0 if wd == 'live' else 1))
for n, m in jobs:
    p = f'{out}/{wd}_{n}_{"em"[m]}'
    if os.path.exists(p+'.png'): continue
    if wd == 'ride' and m:   # only the sky is reflected by the sea
        for ob in bpy.data.objects:
            if ob.type in ('MESH', 'FONT') and ob.name[:6] != 'Sphere': ob['below'] = True
    render(NODES[n], p, mw if m else ew, ms if m else es, mirror=bool(m), ev=EV)
