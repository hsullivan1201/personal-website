"""renders -> what the site serves.  pack.py <renders> <static/station>"""
import sys, os, shutil
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageFilter
src, dst = sys.argv[1], sys.argv[2]; Image.MAX_IMAGE_PIXELS = None
os.makedirs(dst+'/pano', exist_ok=True); os.makedirs(dst+'/geo', exist_ok=True)
def one(f):
    n = f[:-4]; k = n[-1]; im = Image.open(f'{src}/{f}')
    if k == 'w':   # close the pinholes between blossoms, or the water shines through the tree
        z = 3 if im.width < 3000 else 7; im = im.convert('L').filter(ImageFilter.MinFilter(z)).filter(ImageFilter.MaxFilter(z)); im.save(f'{dst}/pano/{n}.webp', quality=70, method=4); return n
    im = im.convert('RGB')
    def out(tag, w, q): (im if w >= im.width else im.resize((w, w//2), Image.LANCZOS)).save(f'{dst}/pano/{n[:-1]}{tag}.webp', quality=q, method=4)
    if k == 'e': out('e6', 6144, 91); out('e4', 4096, 88); out('e1', 1536, 70)
    else: out('m', 2048, 86)
    return n
fs = sorted(f for f in os.listdir(src) if f.endswith('.png') and f[-6:-4] in ('_e', '_m', '_w'))
with ThreadPoolExecutor(2) as p:
    for n in p.map(one, fs): print(n, flush=True)
for g in os.listdir(src):
    if g.endswith('.geo'): shutil.copy(f'{src}/{g}', dst+'/geo/')
