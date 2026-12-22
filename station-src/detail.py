"""the view you arrive at in each spot, at twice the density of the 360, for sharp screens.  detail.py <world> <out> [preview]"""
import sys; from render import *
wd, out = sys.argv[1:3]; q = 8 if len(sys.argv) > 3 else 1; os.makedirs(out, exist_ok=True)
LOOK = {'mezz': (.10, -.12), 'foot': (.12, -.05), 'bench': (-.12, -.07), 'edge': (-.62, -.05), 'phone': (.62, -.06), 'water': (-1.02, .0), 'ride': (1.92, .03)}   # same as station.js
build(wd); lights(wd); S = Shots(out, f'detail_{wd}', {'dead': .6, 'live': .9, 'ride': .8}[wd], q)
for n in {'dead': ['mezz', 'bench', 'edge', 'foot', 'phone'], 'live': ['edge', 'mezz', 'water', 'bench', 'foot', 'phone'], 'ride': ['ride']}[wd]:
    y, p = LOOK[n]; S.shoot(f'{wd}_{n}_d', NODES[n], 10240, {'dead': 24, 'live': 16, 'ride': 24}[wd], (y-.77, y+.77, p-.52, p+.52))
print('DETAIL DONE', wd, flush=True)
