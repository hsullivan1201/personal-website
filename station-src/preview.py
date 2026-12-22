import sys; from render import *
wd = sys.argv[1]; t = time.time(); build(wd); lights(wd); print('build', time.time()-t, len(bpy.data.objects), flush=True)
V = {'ride': (-1.9, 0, 1.1), 'water': (.75, 0, 1.4), 'mezz': (-.42, -.2, 1.3), 'foot': (.35, -.02, 1.3), 'bench': (.55, -.05, 1.3), 'edge': (.75, -.12, 1.4), 'phone': (-.9, -.05, 1.3)}
for n in sys.argv[2].split(','): render(NODES[n], f'/tmp/p_{wd}_{n}', 640, 24, persp=V[n], ev=float(sys.argv[3]) if len(sys.argv) > 3 else 0)
