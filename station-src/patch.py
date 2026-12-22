"""second pass: the parts of each 360 people actually look at, with many more samples, feathered back over the quick render.  patch.py <world> <renders>"""
import sys; from render import *
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
# world: (spot, yaw from, to, pitch from, to, samples)
P = {'dead': [('mezz', -.26, .26, -.30, .13, 128), ('foot', -.45, .12, -.14, .36, 96), ('edge', -1.16, -.12, -.36, .46, 48), ('bench', -.76, .02, -.24, .36, 64), ('phone', .22, 1.02, -.42, .24, 48)],
     'live': [('mezz', -.46, .66, -.44, .24, 48), ('foot', -.36, .50, -.12, .34, 48), ('water', -1.36, -.50, -.40, .28, 32)]}
wd, out = sys.argv[1:3]; EV = {'dead': .6, 'live': .9}[wd]; build(wd); lights(wd); s = bpy.context.scene; r = s.render
for n, y0, y1, p0, p1, spp in P[wd]:
    p = f'{out}/{wd}_{n}_e'
    if os.path.exists(p+'.patched'): continue
    base = np.load(p+'.npy').astype(np.float32); H, Wd = base.shape[:2]
    r.use_border = r.use_crop_to_border = True; r.border_min_x = .5+y0/(2*math.pi); r.border_max_x = .5+y1/(2*math.pi); r.border_min_y = .5+p0/math.pi; r.border_max_y = .5+p1/math.pi
    render(NODES[n], f'{out}/patch_{wd}_{n}', Wd, spp, ev=EV); a = np.load(f'{out}/patch_{wd}_{n}.npy').astype(np.float32); h, w = a.shape[:2]
    # blender's own rounding decides the crop, so line it up by looking instead of guessing
    x, y = round(r.border_min_x*Wd), round((1-r.border_max_y)*H); lum = lambda q: np.log1p(q.mean(-1)); best = min(((np.abs(lum(base[y+dy:y+dy+h, x+dx:x+dx+w])-lum(a)).mean(), dx, dy) for dx in range(-2, 3) for dy in range(-2, 3))); x += best[1]; y += best[2]
    f = 20; ex = np.clip(np.minimum(np.arange(w)+1, w-np.arange(w))/f, 0, 1); ey = np.clip(np.minimum(np.arange(h)+1, h-np.arange(h))/f, 0, 1); m = (ey[:, None]*ex[None])[..., None]
    base[y:y+h, x:x+w] = base[y:y+h, x:x+w]*(1-m)+a*m; Image.fromarray((tonemap(base, EV)*255+.5).astype(np.uint8)).save(p+'.png'); open(p+'.patched', 'w').write(str(best)); print('PATCHED', p, best, flush=True)
