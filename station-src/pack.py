"""renders -> what the site serves: grade, resize, webp.  pack.py <360s> <train + close-ups> <static/station> [only names containing this]"""
import sys, os, json, shutil, ast, re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageFilter
src, src2, dst = sys.argv[1:4]; only = sys.argv[4] if len(sys.argv) > 4 else ''; Image.MAX_IMAGE_PIXELS = None; EV = {'dead': .6, 'live': .9, 'ride': .8}
def grade(a, world):
    """exposure + a filmic curve. the flooded station also gets its highlights squeezed (or the blossom goes white), its shadows opened and a bit more colour"""
    a = np.maximum(a[..., :3], 0).astype(np.float32)*2**EV[world]
    if world == 'dead': L = (a@np.array([.25, .6, .15], np.float32))[..., None]; a = a*(1+.75*np.exp(-L/.05))/(1+np.maximum(L-.42, 0)*.5)
    l = a.max(-1, keepdims=True); w = np.clip((l-1.4)/(l+7), 0, 1) if world == 'dead' else np.clip((l-1)/(l+5), 0, 1)**1.2; a = a*(1-w)+l*w
    if world == 'dead': m = a.mean(-1, keepdims=True); a = np.maximum(m+(a-m)*1.12, 0)
    x = a*(.84 if world == 'dead' else .75); y = np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14), 0, 1); return ((np.where(y <= .0031308, y*12.92, 1.055*y**(1/2.4)-.055))*255+.5).astype(np.uint8)
def strips(a, world): return np.concatenate([grade(a[i:i+256], world) for i in range(0, len(a), 256)])
def save(im, name, w, q, **k): (im if w >= im.width else im.resize((w, round(im.height*w/im.width)), Image.LANCZOS)).save(f'{dst}/pano/{name}.webp', quality=q, method=5, **k)
def full(n):
    w = n.split('_')[0]; p = f'{src}/{n}'
    if n[-2:] in ('_w', '_v'):   # masks. close the pinholes between blossoms, or the water shines through the tree
        im = Image.open(p+'.png'); z = 3 if im.width < 3000 else 7; save(im.convert('L').filter(ImageFilter.MinFilter(z)).filter(ImageFilter.MaxFilter(z)), n, 9999, 70); return n
    a = np.load(p+'.npy')
    if os.path.exists(p+'.patched'):   # patch.py's second pass, lined up the way it found
        _, dx, dy = ast.literal_eval(re.sub(r'np\.float32\(([^)]*)\)', r'\1', open(p+'.patched').read())); b = np.load(f"{src}/patch_{n[:-2]}.npy"); h, wd = b.shape[:2]; y0, y1, p0, p1 = PATCH[n[:-2]]; H, W_ = a.shape[:2]
        x, y = round((.5+y0/(2*np.pi))*W_)+dx, round((1-(.5+p1/np.pi))*H)+dy; f = 20; m = (np.clip(np.minimum(np.arange(h)+1, h-np.arange(h))/f, 0, 1)[:, None]*np.clip(np.minimum(np.arange(wd)+1, wd-np.arange(wd))/f, 0, 1)[None])[..., None].astype(np.float32); a[y:y+h, x:x+wd] = a[y:y+h, x:x+wd]*(1-m)+b*m
    im = Image.fromarray(strips(a, w))
    if n.endswith('_e'): save(im, n+'6', 6144, 90); save(im, n+'4', 4096, 87); save(im, n+'1', 1536, 70)
    else: save(im, n, 2048, 86)
    return n
def piece(n):
    a = np.load(f'{src2}/{n}.npy').astype(np.float32); w = n.split('_')[0]; w = w if w in EV else 'live'
    if a.shape[2] == 4:   # train photos: straight alpha, with colour bled outwards so edges don't go dark
        al = np.clip(a[..., 3:], 0, 1); c = strips(a[..., :3]/np.maximum(al, .02), w).astype(np.float32); k = (al > .5).astype(np.float32); bl = lambda q, r: np.asarray(Image.fromarray(np.clip(q, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r))).astype(np.float32)
        t = bl(c*k, 6)/np.maximum(bl(np.repeat(k*255, 3, 2), 6)/255, .01); c = np.where(al > .3, c, np.clip(t, 0, 255)); Image.fromarray(np.concatenate([c, al*255], -1).astype(np.uint8), 'RGBA').save(f'{dst}/pano/{n}.webp', quality=84, method=5, alpha_quality=80, exact=True)
    else: save(Image.fromarray(strips(a, w)), n, 9999, 84 if n[-2:] == '_d' else 85)
    return n
PATCH = {f'{w}_{n}': b for w, l in re.findall(r"'(dead|live)': (\[\(.*?\)\])", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'patch.py')).read()) for n, *b, _ in ast.literal_eval(l)}
if __name__ == '__main__':
    os.makedirs(dst+'/pano', exist_ok=True); os.makedirs(dst+'/geo', exist_ok=True); shots = {}
    for f in ('train', 'detail_dead', 'detail_live', 'detail_ride'):
        if os.path.exists(f'{src2}/{f}.json'): shots.update(json.load(open(f'{src2}/{f}.json')))
    A = sorted(f[:-4] for f in os.listdir(src) if re.fullmatch(r'(dead|live|ride)_[a-z]+_([em]\.npy|[wv]\.png)', f)); jobs = [(full, n) for n in A if only in n]+[(piece, n) for n in shots if only in n]
    with ProcessPoolExecutor(3) as p:
        for q in [p.submit(f, n) for f, n in jobs]: print(q.result(), flush=True)
    json.dump({n: dict(p=v['p'], r=[round(x, 6) for x in v['r']]) for n, v in shots.items() if os.path.exists(f'{dst}/pano/{n}.webp')}, open(dst+'/pano/shots.json', 'w'))
    for d in (src, src2):
        for g in os.listdir(d):
            if g.endswith('.geo'): shutil.copy(f'{d}/{g}', dst+'/geo/')
