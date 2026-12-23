"""render every 360. usage: panos.py <world> <outdir> <eye width> <eye spp> <mirror width> <mirror spp>
eye = standing there. mirror = the same spot seen from as far below the water as you are above it: that's what the *other* world's water reflects."""
import sys; from render import *
wd, out = sys.argv[1:3]; ew, es, mw, ms = map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True)
EV = {'dead': .6, 'live': .9, 'ride': .8}[wd]
build(wd); lights(wd)
write_geo(PROXY, f'{out}/{wd}.geo')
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
