"""everything the moving train needs. a train going by looks the same as you walking past a parked one, so:
  cap_*   the parked train alone (alpha), seen from points along the platform, the mezzanine and the water, and from under the water for its reflection
  away_*  what the train was hiding, one patch per spot (_e standing there, _m mirrored for the other world's water)
  live.geo without the train, train.geo by itself, and *_v masks: where water shows once the train has gone
train.py <out> [preview]"""
import sys, json; import station; from render import *
from PIL import Image
out = sys.argv[1]; os.makedirs(out, exist_ok=True); PV = len(sys.argv) > 2; Q = 4 if PV else 1; EV = .9
CARS = [(-2.62, 27.2), (-2.62, 50.5)]; TRAIN = []; seen = []
def wrap(f):
    def g(*a, **k):
        b = set(bpy.data.objects); n = len(station.PROXY); r = f(*a, **k); TRAIN.extend(o for o in bpy.data.objects if o not in b); del station.PROXY[n:]; seen.append(a[:2]); return r
    return g
station.car = wrap(station.car); build('live'); lights('live'); assert [tuple(s) for s in seen] == CARS, seen; names = {o.name for o in TRAIN}; print('train objects', len(TRAIN), flush=True)

geo = write_geo
geo(station.PROXY, f'{out}/live.geo')
# a clean closed shell per car: the detailed one has holes where the windows are
half = [(0, 2.28), (.7, 2.235), (1.05, 2.185), (1.262, 2.085), (1.285, 2.02), (1.545, .14), (sx(-.55), -.55)]; sec = half+[(-x, z) for x, z in half[::-1][:-1]]; n = len(sec); parts = []
for cx, cy in CARS:
    L = 11.43; v = np.array([(cx+x, cy+y-(.045*z if y > 0 else -.045*z), z) for y in (-L, L) for x, z in sec]); f = [t for k in range(n) for t in ((k, (k+1) % n, n+(k+1) % n), (k, n+(k+1) % n, n+k))]+[t for e in (0, n) for t in ((e, e+k, e+k+1) for k in range(1, n-1))]; parts.append((v, f))
geo(parts, f'{out}/train.geo')

r = bpy.context.scene.render; BOX = np.array([(cx+x, cy+y, z) for cx, cy in CARS for x in (-1.57, 1.57) for y in np.linspace(-11.9, 11.9, 40) for z in (-.62, 0, 1.2, 2.36)])
def region(p, pad):   # yaw/pitch box around the train from p
    d = BOX-np.array(p); yaw = np.arctan2(d[:, 0], d[:, 1]); pit = np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])); return max(-math.pi, yaw.min()-pad), min(math.pi, yaw.max()+pad), pit.min()-pad, pit.max()+pad
META = Shots(out, 'train', EV, Q); shoot = lambda n, p, w, spp, b, m=False: META.shoot(n, p, w, spp, b, m, True)

ALL = [o for o in bpy.data.objects if o.type in ('MESH', 'FONT', 'CURVE')]; ENV = [o for o in ALL if o.name not in names]
def only_train(on):
    r.film_transparent = on
    for o in ENV: o.hide_set(False); o['envhide'] = on
# 1. the train by itself
only_train(True); spp = 16
for y in (57, 42, 28.6, 15.2, 2, -14, -40): shoot(f'cap_p_{y}', (5.5, y, 1.62), 6144, spp, region((5.5, y, 1.62), .02))
for y in (33, 19, 6): shoot(f'cap_w_{y}', (1.7, y, 1.25), 5120, spp, region((1.7, y, 1.25), .02))
for y in (4.42, -10, -34): shoot(f'cap_z_{y}', (1.6, y, 5.95), 6144, spp, region((1.6, y, 5.95), .02))
for y in (57, 42, 28.6, 15.2, 2, -14, -40): shoot(f'mir_p_{y}', (5.5, y, 1.62), 3072, spp, region((5.5, y, 2*W-1.62), .02), True)
for y in (4.42, -10, -34): shoot(f'mir_z_{y}', (1.6, y, 5.95), 3072, spp, region((1.6, y, 2*W-5.95), .02), True)
only_train(False)
# 2. the station without it
for o in TRAIN: o.hide_render = True
for n in ('mezz', 'foot', 'bench', 'edge', 'phone', 'water'): shoot(f'away_{n}_e', NODES[n], 5120, 20, region(NODES[n], .06))
for n in ('mezz', 'foot', 'bench', 'edge', 'phone'): x, y, z = NODES[n]; shoot(f'away_{n}_m', NODES[n], 2048, 24, region((x, y, 2*W-z), .06), True)
print('TRAIN DONE', flush=True)
