"""Chalk sound built from the same pen data as the picture, so it cannot drift out of sync.
Each stroke is made on its own: a landing tap that rings the board, then grit whose rate, level and brightness follow the speed
and pressure of the hand. Drawings that slide scrape softly, drawings that fall land with a thud, big boards roll on their rails. Then the room itself.
usage: python sound.py film.bin film.json out.wav [level]
level is the loudness of the finished film in LUFS; the json names the sounds of the room
a hall with several boards says in the json how wide its widest view is ("reach", in cm) and where the middles of its boards are ("columns")"""
import numpy as np, json, sys
from scipy.signal import butter, sosfilt, iirpeak, lfilter, fftconvolve
from scipy.io import wavfile
SR = 48000; BIN, JS, OUT = sys.argv[1:4]; rng = np.random.default_rng(5); meta = json.load(open(JS))
LESSON = (sys.argv[5] if len(sys.argv) > 5 else 'lesson' if 'speech' in meta else 'clip') == 'lesson'; LEVEL = float(sys.argv[4]) if len(sys.argv) > 4 else 0 if LESSON else -20.5
OWN, WIDE, RING, LOW, GRIT, WOOD, HUM, END, TOP = (400, 340, 1., .80, .115, .115, .55, 1.2, 15000) if LESSON else (330, 240, 1.06, 1.02, .112, .150, .36, .5, 14000)      # the habits of the two: widest view and board in cm, its ring, body of the chalk, grit, wood, hum, fade at the end, highest sound
FAR = meta.get('reach') or OWN; COLS = np.array(meta.get('columns') or [0.]); WIDE = 250 if meta.get('columns') else WIDE; LIFE = meta.get('sounds', ['clock', 'birds'] if LESSON else []) or []
nf, n = np.fromfile(BIN, np.int32, 2); fps, rate = np.fromfile(BIN, np.float32, 2, offset=8); pen = np.fromfile(BIN, np.float32, n*12, offset=16).reshape(n, 12); cam = np.fromfile(BIN, np.float32, nf*8, offset=16+n*48).reshape(nf, 8)
N = int(nf/fps*SR); dry = np.zeros((N+SR, 2)); room = np.zeros((N+SR, 2))
bp = lambda lo, hi, o=2: butter(o, [lo, hi], 'band', fs=SR, output='sos'); db = lambda v: 10**(v/20); lp = lambda f, x: lfilter([1-np.exp(-2*np.pi*f/SR)], [1, -np.exp(-2*np.pi*f/SR)], x); mellow = lambda x: .35*x+.65*sosfilt(butter(1, 4200, fs=SR, output='sos'), x, axis=0)
FD, FM, FB, FL = bp(650, 2500), bp(1500, 5200), bp(3600, 12500), bp(95, 640)
ct = np.arange(nf)/fps; near = lambda t: 1-np.clip((np.log(np.interp(t, ct, cam[:, 2]))-np.log(18))/(np.log(FAR)-np.log(18)), 0, 1)
def pan(x, t): p = np.clip((x-np.interp(t, ct, cam[:, 0]))/(np.interp(t, ct, cam[:, 2])*.5), -1, 1)*.42; return np.cos((p+1)*np.pi/4)*1.414, np.sin((p+1)*np.pi/4)*1.414
def put(buf, t, s, l=1.0, r=1.0):
    i = int(t*SR)
    if i < 0 or i >= len(buf): return
    s = s[:len(buf)-i]; buf[i:i+len(s), 0] += s*l; buf[i:i+len(s), 1] += s*r
def lay(t, y, xs):
    """a longer sound that moves across the picture with the chalk"""
    l, r = pan(xs, t+np.arange(len(y))/SR); i = int(t*SR); z = min(len(y), len(dry)-i); dry[i:i+z, 0] += (y*l)[:z]; dry[i:i+z, 1] += (y*r)[:z]
def modes(fr, dc, am, dur=.35):
    t = np.arange(int(dur*SR))/SR; o = np.zeros(len(t))
    for f, d, a in zip(fr, dc, am): f *= rng.uniform(.975, 1.025); o += a*np.exp(-t/d)*np.sin(2*np.pi*f*t+rng.uniform(0, .6))
    o[:24] *= np.linspace(0, 1, 24); return o
BF = np.array([88, 134, 192, 258, 348, 470, 640, 880, 1190.])*RING; BD = np.array([62, 58, 50, 42, 34, 26, 19, 13, 9.])/1e3; BA = np.array([.42, .75, 1, .92, .75, .62, .62, .52, .36])
def tap(a, x, y, hard=1.0):
    """chalk meets slate: the board rings differently depending on where it is struck"""
    x = x-COLS[np.abs(COLS-x).argmin()]; w = .45+.55*np.abs(np.sin((np.arange(9)+1)*np.pi*(x+WIDE/2)/WIDE+.4)*np.cos((np.arange(9)%3)*np.pi*(y+65)/130)); s = modes(BF, BD, BA*w)*.55
    c = rng.standard_normal(int(.016*SR))*np.exp(-np.arange(int(.016*SR))/SR/.0038); c = sosfilt(bp(1500, 7500), c); t = modes([2150, 3320, 4900], [.007, .005, .003], [.5, .35, .2], .05); s[:len(c)] += c*1.02*hard; s[:len(t)] += t*.50*hard; return s*a
def knock(fr, dc, am, ms, dur=.3):
    """a blow that is not hard: the longer the two touch, the duller it sounds"""
    w = np.hanning(int(ms*SR/1000)+2); return fftconvolve(modes(fr, dc, am, dur), w/w.sum())
def ring(x, res): return sum(lfilter(*iirpeak(f*rng.uniform(.97, 1.03), Q, fs=SR), x)*w for f, Q, w in res)
def slow(f, L): q = lp(f, lp(f, rng.standard_normal(L))); return np.clip(q/q.std(), -2.5, 2.5)
def board(e):
    """a big board rolls up while its partner comes down. The roughness of the rail is laid out along the way and read as fast as the board moves: pitch and loudness follow the speed by themselves"""
    D = e['t1']-e['t0']; z = np.abs(e['speed']); L = int((D+.12)*SR); T = np.arange(L)/SR; v = np.interp(T, np.r_[np.linspace(0, D, len(z)), D+.07], np.r_[z, 0]); s = v/110; X = np.cumsum(v)/SR; Y = np.cumsum(110*s**.7)/SR; n = int(Y[-1]*50)+9; first = rng.uniform(3, 14); w = int(.03*SR); a0 = .028*rng.uniform(.93, 1.07)*(1-.5*near(e['t0']+T))      # its rails are never as close to the ear as the chalk
    for q in (-1, 1):                                                  # the left rail, the right rail
        h = rng.standard_normal(n)*.5+np.where(rng.random(n) < .025, rng.lognormal(0, .5, n)*rng.choice([-1, 1], n), 0)*2.5; h = sosfilt(butter(1, [.3, 2], 'band', fs=50, output='sos'), h); r = np.interp(Y*50, np.arange(n), h/h.std())      # 50 values to the cm: fine grain, and a bump now and then
        turn = 2*np.pi*X/rng.uniform(13.6, 14.8); y = (r*.45+ring(r, [(66, 3, .45), (98, 4, .75), (147, 5, .95), (212, 5, 1), (305, 6, .8), (430, 6, .4), (610, 6, .18)]))*s**.45*(1+.20*np.sin(turn+rng.uniform(0, 6))+.08*np.sin(2*turn+rng.uniform(0, 6))+.08*slow(6, L)); hit = np.zeros(L)      # wood and slate hum along; no roller is quite round
        for p, a in [(first+17.4*j+d, a) for j in range(int(X[-1]/17.4)+1) for d, a in ((0, 1), (5.6, .38))]:       # a quiet tick at every joint of the rail, for two rollers close together
            p += rng.uniform(-.25, .25)+q*.35; i = int(np.interp(p, X, T)*SR)
            if p < X[-1]-.5: a *= s[i]**.45; m = knock(np.array([136, 243, 402, 618, 905, 1310])*rng.uniform(.94, 1.07), [.030, .026, .020, .015, .010, .006], [.45, .55, 1, .85, .5, .2], 1.3, .2)[:L-i]; y[i:i+len(m)] += m*a*2.9*rng.uniform(.8, 1.2); hit[i] += a
        g = np.where(rng.random(L) < v*.55/SR, rng.lognormal(0, .7, L)*rng.choice([-1, 1], L), 0)*(.55+1.3*lfilter([1], [1, -np.exp(-1/(.030*SR))], hit)); y += ring(g, [(590, 9, .9), (840, 10, 1), (1230, 11, .7), (1610, 11, .35)])*s**.4*24      # the frame rattles faintly, most of all behind a joint
        c = 2*np.pi*X/rng.uniform(.34, .38)+1.2*slow(7, L); y += (np.sin(c)+.35*np.sin(2*c+1))*s**1.2*.42+sosfilt(bp(190, 760), rng.standard_normal(L))*s**2*1.25      # the strands of the cable on their wheel; air
        y = sosfilt(butter(2, [45, 1900], 'band', fs=SR, output='sos'), y)*a0; y[:w] *= np.hanning(2*w)[:w]; y[-w:] *= np.hanning(2*w)[w:]; lay(e['t0'], y, np.full(L, e['x']+q*120.))
def stop(e):
    """it settles on its rubber: a soft, dull thud and a short rattle that is damped at once. Where its partner stops a moment earlier or later, the first of the two is the lighter one; a board that stops alone has only its counterweight to follow"""
    t = e['t0']; v = max(abs(e['v']), 3.); mate = [q['t0']-t for q in meta['events'] if q['kind'] == 'stop' and q is not e and q['x'] == e['x'] and abs(q['t0']-t) < .4]; f, a = (1, 1) if not mate else (1.07, .8) if max(mate) > 0 else (.97, 1); h = .11*(v/14)**.25*(1-.5*near(t))*a; l, r = pan(e['x'], t)
    put(dry, t, knock(np.array([58, 86, 127, 184, 262, 370, 520])*f, [.10, .085, .068, .050, .034, .023, .015], [.45, .8, 1, .9, .7, .5, .3], 4.2*(14/v)**.2, .5)*h, l, r)
    if not mate: put(dry, t+rng.uniform(.075, .095), knock([70, 109, 163, 241, 345], [.07, .06, .05, .034, .022], [.6, 1, .9, .6, .35], 5, .4)*h*.35, l, r)
    t += .014
    for a in (1, .62, .40, .24, .13): put(dry, t, knock([410, 655, 980, 1420], [.014, .010, .007, .005], [1, .8, .5, .2], .8, .12)*h*a*.45, *pan(e['x']+rng.choice([-120, 120]), t)); t += rng.uniform(.016, .026)
MOVES = ('slide', 'fall', 'land', 'blow', 'dash', 'swap') if LESSON else (); moved = np.zeros_like(dry) if any(e['kind'] in MOVES for e in meta['events']) else None; chalk, dice, own, last = dry, rng, np.random.default_rng(6), 0      # what a program learned later throws dice of its own, so that its older films keep their sound to the last bit
for e in meta['events']:
    if e['kind'] in ('board', 'stop'): continue
    k = near(e['t']); rng, dry = (own, moved) if e['kind'] in MOVES else (dice, chalk)
    if e['kind'] == 'stroke':
        i0 = int(round(e['t']*rate)); i1 = min(n, i0+int(round(e['dur']*rate))); m = int((i1-i0)/rate*SR)+1; u = np.linspace(i0, i1-1, m); at = np.arange(i0, i1); v = np.interp(u, at, pen[i0:i1, 9]); p = np.interp(u, at, pen[i0:i1, 3]); xs = np.interp(u, at, pen[i0:i1, 0]); side = not LESSON and e.get('r', .5) > 1.1
        gap = e['t']-last; a = np.clip(.34+.55*min(gap, .5)/.5, .3, 1)*rng.uniform(.75, 1.15)*(1.25 if last == 0 else 1)*(.35 if side else 1); last = e['t']+e['dur']; put(dry, e['t']-.0008, tap(.44*a, e['x'], e['y'], .8+.7*k), *pan(e['x'], e['t']))
        s = np.clip(v/125, 0, 1.5); pad = int(.05*SR); L = m+pad; env = np.r_[(s**(.80-.42*k))*np.clip(p, 0, 1.1)**.9, np.zeros(pad)]; env = lfilter([1-np.exp(-1/(.0022*SR))], [1, -np.exp(-1/(.0022*SR))], env); S = np.r_[s, np.full(pad, s[-1])]
        hit = rng.random(L) < np.clip(np.r_[v, np.full(pad, 0)]*62/SR, 0, .5); g = np.where(hit, rng.lognormal(0, .95, L)*rng.choice([-1, 1], L), 0)*.95+rng.standard_normal(L)*.34        # single grains let go one by one
        rough = lp(95, rng.standard_normal(L)); rough = 1+.55*np.clip(rough/rough.std(), -1.6, 2.6); g = g*env*np.clip(rough, .12, 3)
        q = sosfilt(FD, g)*(LOW-.18*S)+sosfilt(FM, g)*.68+sosfilt(FB, g)*(.10+.24*S)*(.70+.45*k); d = rng.uniform(.955, 1.045)
        for f, Q, w in [(1240, 9, .30), (1710, 11, .42), (2180, 13, .42), (2890, 14, .60), (3720, 11, .40), (4850, 9, .28)]: b_, a_ = iirpeak(f*d*rng.uniform(.985, 1.015), Q, fs=SR); q += lfilter(b_, a_, g)*w*(.8 if side else 2.1)
        lo = sosfilt(FL, rng.standard_normal(L)*env*np.clip(rough, .2, 3)); lb = lo*.30
        for f in (152, 238, 391, 560): b_, a_ = iirpeak(f*rng.uniform(.97, 1.03), 6, fs=SR); lb += lfilter(b_, a_, lo)*.68
        y = (q*GRIT+lb*WOOD)*rng.uniform(.88, 1.1)*(.62 if side else 1); y[-pad:] *= np.linspace(1, 0, pad)**2; lay(e['t'], y, np.r_[xs, np.full(pad, xs[-1])])
        put(dry, last, sosfilt(bp(1800, 7000), rng.standard_normal(200)*np.exp(-np.arange(200)/40))*.018, *pan(xs[-1], last))
    elif e['kind'] in ('slide', 'fall') and e.get('speed'):            # a whole drawing glides over the slate: many soft grains at once, no tap
        L = int(e['dur']*SR); z = np.array(e['speed']); T = np.arange(L)/SR; v = np.interp(T, np.arange(len(z))*.02, z); xs = np.interp(T, np.arange(len(z))*.02, np.array(e['x'])); s = lp(18, np.clip(v/90, 0, 1.7)); fl = lp(13, rng.standard_normal(L)); fl = 1+.26*np.clip(fl/fl.std(), -2, 2.4); air = e['kind'] == 'fall'; g = rng.standard_normal(L); gr = np.where(rng.random(L) < np.clip(v*34/SR, 0, .4), rng.lognormal(0, .8, L)*rng.choice([-1, 1], L), 0)
        y = (sosfilt(bp(420, 1700), g)*(.55 if air else .42)+sosfilt(bp(1500, 5200), g*.6+gr*.9)*(.16 if air else .40)+sosfilt(bp(140, 420), g)*(.5 if air else .3))*s**(1.1 if air else .8)*fl*(.55 if air else .62)*e.get('gain', 1); w = int(.03*SR); y[:w] *= np.linspace(0, 1, w); y[-w:] *= np.linspace(1, 0, w); lay(e['t'], y, xs)
    elif e['kind'] == 'land':                                          # it lands: a low knock of the whole board, then a breath of dust
        h = e['hard']; put(dry, e['t'], modes([58, 92, 141, 213, 305], [.110, .085, .060, .040, .026], [.8, .95, .8, .5, .3], .4)*.21*h, *pan(e['x'], e['t'])); put(dry, e['t']-.0008, tap(.30*h**.7, e['x'], np.clip(e['y'], -60, 60), .7), *pan(e['x'], e['t'])); w = int(.30*SR); put(dry, e['t']+.004, sosfilt(bp(900, 6500), rng.standard_normal(w)*np.exp(-np.arange(w)/SR/.060))*.030*h, *pan(e['x'], e['t']))
    elif e['kind'] == 'blow':                                          # blown away: a breath from close by, and the grains that fly
        L = int(e['dur']*SR); u = np.linspace(0, 1, L); g = rng.standard_normal(L); fl = lp(9, rng.standard_normal(L)); fl = 1+.30*np.clip(fl/fl.std(), -2, 2); gr = np.where(rng.random(L) < 260*(1-u)/SR, rng.lognormal(0, .8, L)*rng.choice([-1, 1], L), 0)
        y = (sosfilt(bp(380, 1500), g)*.60+sosfilt(bp(1500, 5200), g)*.34)*np.clip(u/.16, 0, 1)**1.5*(1-u)**1.3*fl*.115+sosfilt(FB, gr)*.10*(1-u); put(dry, e['t'], y, *pan(e['x'], e['t']))
    elif e['kind'] == 'dash': put(dry, e['t'], tap(.12, e['x'], e['y'], .6), *pan(e['x'], e['t'])); w = max(200, int(min(.12, e['dur'])*SR)); put(dry, e['t'], sosfilt(FM, rng.standard_normal(w))*np.hanning(w)*.024, *pan(e['x'], e['t']))
    elif e['kind'] == 'pat': put(dry, e['t'], modes([66, 104, 158, 240], [.075, .06, .045, .03], [1, .8, .5, .25], .22)*.16, *pan(e['x'], e['t'])); w = int(.05*SR); put(dry, e['t'], sosfilt(bp(300, 1900), rng.standard_normal(w)*np.exp(-np.arange(w)/SR/.012))*.075, *pan(e['x'], e['t'])); last = e['t']
    elif e['kind'] == 'wipe':                                          # felt on slate: soft, wide, no grit, louder and brighter the faster it goes
        i0 = int(round(e['t']*rate)); i1 = min(n, i0+int(round(e['dur']*rate))); L = int((i1-i0)/rate*SR); u = np.linspace(i0, i1-1, L); v = np.interp(u, np.arange(i0, i1), pen[i0:i1, 9]); xs = np.interp(u, np.arange(i0, i1), pen[i0:i1, 0]); s = np.clip(v/420, 0, 1.6); g = rng.standard_normal(L)
        fl = lp(16, rng.standard_normal(L)); fl = 1+.30*np.clip(fl/fl.std(), -2, 2.4); y = (sosfilt(bp(140, 620), g)*.80+sosfilt(bp(620, 2100), g)*(.42+.40*s)+sosfilt(bp(2100, 6200), g)*(.05+.22*s))*lp(24, s**1.15)*fl*.145; w = int(.04*SR); y[:w] *= np.linspace(0, 1, w); y[-w:] *= np.linspace(1, 0, w); lay(e['t'], y, xs); last = e['t']+e['dur']
    elif e['kind'] in ('drop', 'pick', 'swap'):                        # chalk on wood, or two pieces touching in the hand
        l, r = pan(e['x'], e['t'])
        for dt, a in {'drop': [(0, 1), (.052, .45), (.088, .22)], 'pick': [(0, .4), (.03, .55)], 'swap': [(0, .42), (.047, .26)]}[e['kind']]: put(dry, e['t']+dt+rng.uniform(0, .006), modes([212, 640, 1130, 1880, 3150, 4600], [.030, .022, .017, .011, .008, .005], [.5, .8, 1, .8, .55, .3], .15)*.050*a, l, r)
        if e['kind'] == 'pick': w = int(.09*SR); put(dry, e['t']-.05, sosfilt(FM, rng.standard_normal(w))*np.hanning(w)*.020, l, r)
rng, dry = own, chalk
if moved is not None: dry += mellow(moved)*db(1.3)                     # drawings that move sound as in the silent clips, and as loud beside the strokes as there
for e in meta['events']:
    if e['kind'] == 'board': board(e)
    elif e['kind'] == 'stop': stop(e)
rng = dice
# --- the room itself
if 'clock' in LIFE:
    soft = .55 if 'night' in LIFE else 1
    for i in range(int(N/SR)+1): put(room, i+.004, modes([1890, 2750, 3860, 5200] if i % 2 else [1760, 2590, 3700, 5050], [.012, .009, .007, .004], [.8, 1, .6, .35], .09)*(.0068 if i % 2 else .0056)*soft*(1-.45*near(float(i))), .75 if soft == 1 else 1.2, 1.2 if soft == 1 else .75)
if 'birds' in LIFE:                                                    # sparrows, on the other side of the glass
    t = 2.2
    while t < N/SR-1:
        side = rng.uniform(.3, .7); f0 = rng.uniform(3500, 4700)
        for k in range(rng.integers(2, 6)):
            w = int(rng.uniform(.045, .10)*SR); u = np.linspace(0, 1, w); f = f0*(1+rng.uniform(-.06, .22)*u+rng.uniform(.03, .12)*np.sin(np.pi*u*rng.uniform(1, 3))); put(room, t, np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*u)**1.5*.0030*rng.uniform(.5, 1), 1.3*side+.3, .9-side*.6); t += w/SR+rng.uniform(.03, .13)
        t += rng.uniform(2.5, 7)
if 'night' in LIFE:                                                    # crickets far below the window, and the small flame of the lamp
    for f0, gap, amp, l, r in ((4350, .62, .0011, .5, 1.2), (4720, .83, .0007, .3, 1.3)):
        t = rng.uniform(.2, .6)
        while t < N/SR:
            for k in range(3): w = int(.016*SR); put(room, t+k*.034, np.sin(2*np.pi*f0*np.arange(w)/SR)*np.hanning(w)*amp*rng.uniform(.7, 1), l, r)
            t += gap*rng.uniform(.94, 1.07)
    for t in np.cumsum(rng.exponential(.55, int(N/SR*2.4)+2)): w = int(rng.uniform(.002, .006)*SR); put(room, t, sosfilt(bp(900, 5000), rng.standard_normal(w+60)*np.exp(-np.arange(w+60)/w*2.2))*.0030*rng.lognormal(0, .6), .6, 1.2)
M = N+SR; hum = sum(sosfilt(bp(lo, hi, 2), rng.standard_normal((M, 2)), axis=0)*g for lo, hi, g in [(18, 60, .205), (55, 125, .150), (110, 300, .082), (280, 760, .030)]); air = sosfilt(bp(700, 3800, 1), rng.standard_normal((M, 2)), axis=0); slow = np.interp(np.arange(M)/SR, np.arange(0, M/SR+3, 1.3), rng.uniform(.25, 1.2, len(np.arange(0, M/SR+3, 1.3)))); room += hum*HUM+air*.0008*slow[:, None]
# --- the reverb of a room this size; close shots sound close, the wide shot lets the room in
R = int(.85*SR); tr = np.arange(R)/SR; ir = np.zeros((R, 2)); big = (1.22 if 'night' in LIFE else 1.)*(FAR/OWN)**.5
for lo, hi, rt, g in [(110, 450, .72, .8), (450, 1800, .60, 1.0), (1800, 5200, .42, .85), (5200, 13000, .26, .55)]: ir += sosfilt(bp(lo, hi), rng.standard_normal((R, 2)), axis=0)*np.exp(-6.9*tr/(rt*big))[:, None]*g
ir[:int(.009*SR)] = 0
for d, g in [(.0073, .55), (.0112, .5), (.0168, .42), (.0231, .34), (.0317, .28), (.0436, .2)]: ir[int(d*big*SR), 0] += g*7; ir[int((d*big+.0009)*SR), 1] += g*7
ir /= np.sqrt((ir**2).sum(0)); K = near(np.arange(M)/SR)[:, None]; wet = np.stack([fftconvolve(dry[:, c], ir[:, c])[:M] for c in (0, 1)], 1); wr = np.stack([fftconvolve(room[:, c]*.5, ir[:, c])[:M] for c in (0, 1)], 1); far = sosfilt(butter(1, 5200, fs=SR, output='sos'), dry, axis=0)
mix = dry*(.42+.98*K)*(.45+.55*K)+far*(.42+.98*K)*(.55-.55*K)+wet*(.24-.12*K)+room+wr*.5; mix = mix[:N]
if not LESSON: mix = mellow(mix)
mix = sosfilt(butter(2, TOP, fs=SR, output='sos'), mix, axis=0); mix[:int(.02*SR)] *= np.linspace(0, 1, int(.02*SR))[:, None]; f = int(END*SR); mix[-f:] *= (np.cos(np.linspace(0, np.pi, f))*.5+.5)[:, None]
# --- loudness as streaming services measure it (ITU-R BS.1770), then a soft ceiling
def lufs(x):
    A = 10**(3.9998/40); w = 2*np.pi*1681.97/SR; al = np.sin(w)/(2*.7072); c = np.cos(w); r = 2*np.sqrt(A)*al; b = np.array([A*((A+1)+(A-1)*c+r), -2*A*((A-1)+(A+1)*c), A*((A+1)+(A-1)*c-r)]); a = np.array([(A+1)-(A-1)*c+r, 2*((A-1)-(A+1)*c), (A+1)-(A-1)*c-r]); y = sosfilt(butter(2, 38.1, 'high', fs=SR, output='sos'), lfilter(b/a[0], a/a[0], x, axis=0), axis=0); h = int(.1*SR); q = (y**2).sum(1)[:len(y)//h*h].reshape(-1, h).mean(1); p = np.convolve(q, np.ones(4)/4, 'valid'); p = p[p > 10**((-70+.691)/10)]; p = p[p > p.mean()*.1]; return -.691+10*np.log10(p.mean())
def ceiling(x, c, k): a = np.abs(x); k = c*k; return np.where(a > k, np.sign(x)*(k+(c-k)*np.tanh((a-k)/(c-k))), x)
lid = (db(-2.2), .7) if LESSON else (db(-2.6), .68); G = db(LEVEL) if LESSON else 1.
for _ in range(0 if LESSON else 4): G *= db(LEVEL-lufs(ceiling(mix*G, *lid)))
mix = ceiling(mix*G, *lid); wavfile.write(OUT, SR, (mix*32767).astype(np.int16)); print(f'{N/SR:.1f} s, {lufs(mix):.1f} LUFS, peak {20*np.log10(np.abs(mix).max()):.1f} dBFS')
