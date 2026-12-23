"""One-time bake of the board surface: tone, eraser swipes, micro grain, leaf shadows. The same for every room.
usage: python board.py <out_dir>"""
import numpy as np, sys, os, time
from scipy.ndimage import gaussian_filter, gaussian_filter1d, zoom
from PIL import Image, ImageDraw
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(11); T0 = time.time()
BW, BH, P = 240, 130, 24; W, H = BW*P, BH*P

def fft_noise(n, lo, hi, seed, slope=1.0, aniso=1.0):
    """tileable band-pass noise, features between lo and hi pixels, unit variance"""
    r = np.random.default_rng(seed); f = np.fft.rfft2(r.standard_normal((n, n), dtype=np.float32))
    ky = np.fft.fftfreq(n)[:, None]*aniso; kx = np.fft.rfftfreq(n)[None]; k = np.sqrt(kx*kx+ky*ky)+1e-9
    band = np.exp(-(k*lo)**2*1.2)*(1-np.exp(-(k*hi)**2*1.2))*k**-slope; x = np.fft.irfft2(f*band, s=(n, n)).astype(np.float32)
    return (x-x.mean())/x.std()
def uniform(x):
    """histogram-equalise to 0..1, so 'press at 0.7' really covers 70 % of the surface"""
    o = np.empty(x.size, np.float32); o[np.argsort(x, axis=None)] = np.linspace(0, 1, x.size, dtype=np.float32); return o.reshape(x.shape)
def save(name, a): a = np.ascontiguousarray(a); h = list(a.shape)+[1]*(3-a.ndim); f = open(f'{OUT}/{name}.bin', 'wb'); np.array(h[:3], np.int32).tofile(f); a.tofile(f); f.close(); print(f'{name:7s}', a.shape, a.dtype, f'{time.time()-T0:.1f}s', flush=True)

# --- micro grain: 16 x 16 cm at 128 px/cm, the tooth that catches the chalk
N = 2048
g = 0.95*fft_noise(N, 3.0, 9, 1, .3)+0.75*fft_noise(N, 8, 26, 2, .5)+0.34*fft_noise(N, 26, 110, 3, .8)
save('micro', uniform(g))
# --- general tileable noise for the chalk stick and for streaks
save('noise', np.stack([uniform(fft_noise(512, 2.5, 14, 5, .6)), uniform(fft_noise(512, 10, 90, 6, 1.0))], -1))

# --- what earlier chalk left behind: only powder, wiped into streaks
dust = np.full((H, W), .030, np.float32)
tile = np.tile(uniform(fft_noise(1024, 2.2, 12, 8, .4)), (4, 8))[:H, :W]
dust = 0.62*gaussian_filter(dust, 2.4)*np.clip(tile*2.4-0.35, 0, 1)

yy = np.arange(H, dtype=np.float32)/P
def swipe(x0, x1, yc, slope, bow, h, keep, lay, seed):
    """one pass of a felt eraser: lifts most chalk and smears the rest softly along the way the arm goes"""
    r = np.random.default_rng(seed); a, b = int(max(0, x0)*P), int(min(BW, x1)*P); n = b-a
    if n < 50: return
    t = (np.arange(a, b, dtype=np.float32)/P-x0)/(x1-x0); cy = yc+slope*(t-.5)*(x1-x0)+bow*np.sin(np.pi*t); ya, yb = int(max(0, (cy.min()-h/2-1)*P)), int(min(H, (cy.max()+h/2+1)*P))
    if yb-ya < 10: return
    v = (yy[ya:yb, None]-cy[None])/h                                                                    # -0.5 .. 0.5 across the felt
    soft = lambda q: q*q*(3-2*q)
    m = soft(np.clip((0.5-np.abs(v))*h/2.2, 0, 1))*soft(np.clip(np.minimum(t, 1-t)*(x1-x0)/14, 0, 1))
    s = gaussian_filter1d(r.standard_normal(700).astype(np.float32), 11)*1.5+gaussian_filter1d(r.standard_normal(700).astype(np.float32), 48)*8.5
    along = np.interp(t, np.linspace(0, 1, 9), r.uniform(.35, 1.5, 9)).astype(np.float32)                 # the hand does not press evenly
    idx = np.clip((v+0.5)*699, 0, 699).astype(np.int32); st = np.clip(0.5+0.32*s[idx], 0, 1.6)
    sub = dust[ya:yb, a:b]; dust[ya:yb, a:b] = sub*(1-m)+(sub*keep*(0.62+0.7*st)+lay*st*along)*m
s = 100
for layer, (keep, lay) in enumerate([(0.42, 0.026), (0.66, 0.022)]):
    y = -4.0
    while y < BH+8:
        x = -25 if layer == 0 else -60
        while x < BW:
            L = rng.uniform(55, 120); s += 1; swipe(x, x+L, y+rng.uniform(-5, 5), rng.uniform(-.38, .14), rng.uniform(-9, 9), 13, keep, lay*rng.uniform(.4, 1.6), s); x += L*rng.uniform(.5, .8)
        y += rng.uniform(8, 11.5)
for k in range(9):                                                                                       # a few careless wipes
    s += 1; x = rng.uniform(-10, 180); swipe(x, x+rng.uniform(45, 95), rng.uniform(12, 118), rng.uniform(-.5, .2), rng.uniform(-12, 12), 12, 0.80, 0.040, s)
cl = zoom(fft_noise(256, 9, 120, 21, 1.4)[:131, :], (H/131, W/256), order=1)[:H, :W]
dust = dust*(0.86+0.10*cl)+0.010+0.006*cl
edge = np.exp(-yy[::-1]/3.2)[:, None]*(0.055+0.03*np.interp(np.arange(W), np.linspace(0, W, 90), rng.random(90))[None])         # powder that gathers above the tray
dust += edge.astype(np.float32)
for k in range(1500):                                                                                    # specks that no duster ever catches
    x, y, q, z = rng.uniform(1, W/P-1)*P, rng.uniform(1, H/P-1)*P, rng.uniform(.5, 1.1)+1.3*rng.random()**6, rng.uniform(.12, .55); i, j = int(x), int(y); gy, gx = np.mgrid[j-5:j+6, i-5:i+6]; dust[j-5:j+6, i-5:i+6] += (z*np.exp(-((gx-x)**2+(gy-y)**2)/(2*q*q))).astype(np.float32)
tone = 0.5+0.13*zoom(fft_noise(256, 5, 70, 22, 1.2)[:131, :], (H/131, W/256), order=1)[:H, :W]+0.05*(tile-.5)
save('surface', np.stack([np.clip(np.sqrt(np.clip(dust, 0, 1))*255, 0, 255), np.clip(tone*255, 0, 255)], -1).astype(np.uint8))

# --- leaf shadows: two soft branches from a tree outside the window; the engine sways them
def leaves(seed, n, blur):
    q = 4; w, h = 420, 260; im = Image.new('L', (w*q, h*q), 0); d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
    for _ in range(n):
        x, y, a = r.uniform(-20, w), r.uniform(-20, h*0.9), r.uniform(-.5, .9); L = r.uniform(60, 130); k = r.uniform(-.006, .006); pts = []
        for i in range(40): pts.append((x*q, y*q)); x += L/40*np.cos(a); y += L/40*np.sin(a); a += k*L/40*3
        d.line(pts, fill=150, width=int(1.3*q))
        for i in range(3, 40, 2):
            for sd in (-1, 1):
                if r.random() < .25: continue
                b = r.uniform(.5, 1.1)*sd+np.arctan2(pts[i][1]-pts[i-1][1], pts[i][0]-pts[i-1][0]); l, wd = r.uniform(6, 13)*q, r.uniform(2, 3.8)*q; cx, cy = pts[i]
                ts = np.linspace(0, 1, 14); up = [(cx+l*t*np.cos(b)-wd*np.sin(np.pi*t**.8)*np.sin(b), cy+l*t*np.sin(b)+wd*np.sin(np.pi*t**.8)*np.cos(b)) for t in ts]; dn = [(cx+l*t*np.cos(b)+wd*np.sin(np.pi*t**.8)*np.sin(b), cy+l*t*np.sin(b)-wd*np.sin(np.pi*t**.8)*np.cos(b)) for t in ts[::-1]]
                d.polygon(up+dn, fill=255)
    return gaussian_filter(np.asarray(im, np.float32)/255, blur*q)[::2, ::2]
save('leaves', np.stack([leaves(4, 9, 2.6), leaves(9, 7, 4.2)], -1))
if len(sys.argv) > 2:
    b = np.clip(dust[::6, ::6], 0, 1)[..., None]; v = np.array([.024, .040, .031])*(0.7+0.6*tone[::6, ::6, None])*(1-b)+np.array([.8, .78, .72])*b
    Image.fromarray((np.clip(v*2.2, 0, 1)**(1/2.2)*255).astype(np.uint8)).save(sys.argv[2])
