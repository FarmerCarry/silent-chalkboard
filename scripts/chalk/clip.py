"""A silent clip: where the chalk is at every instant, which drawings move, and where the camera looks.

    META = dict(title='Gravity', room='day')
    def clip(L):
        L.title('Gravity')                                  close on the chalk, then back along the word, then a line under it
        ground = kit.ground(62, -34, 96)
        L.look(ground); L.sketch(ground)                    the camera goes there, the hand draws it
        apple = L.thing('the apple')                        a drawing that can move
        apple.sketch(kit.apple(62, 26, 26))
        apple.fall(-34); L.until(apple)                     it falls until it touches this height
        L.sentence('Earth pulls', 'it down.')               the one short sentence, under the title
        L.finish()                                          chalk down, the whole room

Board coordinates in cm: 240 wide, 130 high, (0, 0) in the middle, y up. Ink stays within x -116..116 and y -61..61."""
import json, math, os, random, re, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.spatial import cKDTree
import hand, kit
from moves import *
from moves import warn
kit.FLOATS = hand.KERN = True                               # how clips have always measured and spaced

SMOOTH = .36                                                # how softly the camera moves, in seconds
AXIS = np.array([.41, -.53, .745]); AXIS = AXIS/np.linalg.norm(AXIS)      # how the hand holds the stick
HERE = os.path.dirname(os.path.abspath(__file__))+os.sep
ROOMS = os.path.join(HERE, '..', '..', 'assets', 'rooms')
AIR = lambda size: 1.6+.07*size                          # how far apart two lines of writing stay, from the middle of one stroke to the other
def find_room(name):
    p = f'{ROOMS}/{name}/room.txt'; os.path.exists(p) or sys.exit(f"There is no room called {name!r}. Rooms: {', '.join(sorted(os.listdir(ROOMS)))}"); return Room(p, name)

class Clip(Stage):
    ADVICE = " (L.look, or view='board' while the sentence is written)"
    def __init__(s, room='day', seed=1):
        room = find_room(room); s._stage(room, 116, 61, -72 if room.columns else -69, 108, 1.3); s.rows = []; s.t = 0.; s.pos = np.array([-108., 56., 6.]); s.col = 0; s.r = .5; s.nst = 0; s.keys = []; s.events = []; s.rnd = random.Random(seed); s.text = []; s.problems = {}; s.drawn = []; s.slant = 7.; s.ended = False; s.haste = None; s.pace = 1.
    # --- mistakes are collected, with the line of the script they come from, so that one check finds them all
    def complain(s, text): w = s._where(); s.problems[(text.split(' (')[0], w)] = f'{text}   [{w}]'
    def _where(s):
        f = sys._getframe(2)
        while f.f_back and f.f_code.co_filename.startswith(HERE): f = f.f_back
        return f'{os.path.basename(f.f_code.co_filename)}, line {f.f_lineno}'
    def claim(s, name, P, pad=1.):
        """ink stays on the board, and no drawing runs into a word"""
        P = np.asarray(P, float); b = (P[:, 0].min()-pad, P[:, 1].min()-pad, P[:, 0].max()+pad, P[:, 1].max()+pad)
        if b[0] < -s.xm or b[2] > s.xm or b[1] < -s.ym or b[3] > s.ym: s.complain(f'LAYOUT: {name} leaves the board (x {b[0]:.1f} to {b[2]:.1f}, free: {-s.xm} to {s.xm}; y {b[1]:.1f} to {b[3]:.1f}, free: {-s.ym} to {s.ym})')
        for n, q, Q, g in s.boxes:
            if (n == name == 'drawing') or g is not s.group and (g or s.group): continue        # moving things are checked on their way, in build
            if b[0] < q[2] and q[0] < b[2] and b[1] < q[3] and q[1] < b[3] and (d := min(np.hypot(Q[:, 0]-u, Q[:, 1]-v).min() for u, v in P[::3])) < 1.3: s.complain(f'LAYOUT: {name} touches {n} (gap {math.floor(d*10)/10:.1f} cm, needs 1.3)')
        s.boxes.append((name, b, P, s.group))
    # --- the hand
    def _emit(s, x, y, z, p):
        n = len(x); a = np.zeros((n, 12), np.float32); a[:, 0], a[:, 1] = s._w(x, y); a[:, 2], a[:, 3] = z+s.here.z, p; a[:, 4] = s.r; a[:, 5] = s.col+s._tag(); a[:, 10] = s.nst; s.rows.append(a); s.t += n/RATE; s.pos = np.array([x[-1], y[-1], z[-1]], float); return a
    def go(s, x, y, z=0., lift=None, T=None, way=None):
        """fly to a point; z = 0 means land there. way = the first part of the stroke that will be drawn from there"""
        if s.down: s._pick(x)
        p0 = s.pos; d = math.hypot(x-p0[0], y-p0[1]); T = T or (min(.40, .10+.0021*d) if s.haste else (.058+.0098*d**.82)/s.pace**.8); s.haste = None;
        if z == 0 and s.keys and not s.keys[-1][3] and s.t < s.keys[-1][0]+1.1: T = max(T, s._seen(x, y, way)-s.t)      # the picture gets there first
        h = lift if lift is not None else min(8.5, .85+.20*d); n = max(4, int(T*RATE)); u = np.arange(1, n+1)/n; e = ease(u)
        zz = p0[2]*(1-e)+z*e+h*np.sin(np.pi*u**.85)**1.1*(1 if z == 0 or p0[2] < 1 else .4); s._emit(p0[0]+(x-p0[0])*e, p0[1]+(y-p0[1])*e, np.maximum(zz, z if z else 0.), np.zeros(n))
    def _seen(s, x, y, way):
        """the moment from which a point, and the way that the chalk takes from there, stand in the picture while the camera is moving (its moves are smoothed, see build)"""
        K = sorted((k for k in s.keys if not k[3]), key=lambda k: k[0]); u = np.arange(s.t-1.2, K[-1][0]+1.6, .02); n = 60                       # n: the samples before now
        X, Y, W = (gaussian_filter1d(np.interp(u, [k[0] for k in K], q), SMOOTH/.02, mode='nearest') for q in zip(*((*k[2], math.log(k[1])) for k in K))); W = np.exp(W)
        (x, y), way = s._w(x, y), way and s._w(*way); ok = (np.abs(x-X) < .435*W) & (np.abs(y-Y) < .43*W*9/16)
        for q, C, f in ((0, X, .45), (1, Y, .44*9/16)):
            for e in (way[q].min(), way[q].max()) if way is not None else (): ok &= (np.abs(e-C) < f*W) | (abs(e-C[-1]) > f*W[-1])          # what the last view does not show either cannot be waited for
        stays = [i for i in range(n, len(u)) if ok[i:i+25].all()]; return u[stays[0]] if stays else K[-1][0]+.45
    def _stack(s, lines, x, y, size, tight=2.15):
        """the heights of several lines: evenly spaced, as close as they may stand without a tail touching the letters below; and the lowest ink"""
        ink = lambda t, v: np.array([p for _, q in hand.write(t, x, v, size, slant=s.slant) for p in q])
        for d in np.arange(tight, 3.3, .07):
            P = [ink(t, y-i*d*size) for i, t in enumerate(lines)]
            if all(cKDTree(a).query(b[::2])[0].min() > AIR(size) for a, b in zip(P, P[1:])): break
        return [y-i*d*size for i in range(len(lines))], P[-1][:, 1].min(), P[0]
    def wait(s, T, hover=True):
        """the hand hovers for T seconds"""
        n = max(1, int(T*RATE)); u = np.arange(1, n+1)/RATE; p = s.pos.copy()
        if s.down: s._emit(np.full(n, p[0]), np.full(n, p[1]), np.full(n, p[2]), np.zeros(n)); return
        if hover and p[2] < 2.5: e = ease(u/.45); z = p[2]+(3.4-p[2])*e; x = p[0]+2.6*e; y = p[1]-1.*e
        else: x, y, z = (np.full(n, q) for q in p)
        f = np.clip(u/.6, 0, 1); s._emit(x+.35*np.sin(u*1.7)*f, y+.45*np.sin(u*2.3)*f, z, np.zeros(n))
    def until(s, t):
        """the hand hovers until the moment t; or, given a moving thing, until it has arrived"""
        t = t.done if isinstance(t, Thing) else t
        if t-s.t > .004: s.wait(t-s.t)
    def swap(s, color):
        """another colour: the hand dips out of the picture and is back in half a second"""
        if s.down: s.col = COL[color]; return
        k = s.keys[-1] if s.keys else None; low = s.tray if k is None or k[3] else max(s.tray, k[2][1]-k[1]*9/32-7-s.here.now); x = float(np.clip(s.pos[0]+7, -108, 108)); y = min(low, s.pos[1]-6); d = math.hypot(x-s.pos[0], y-s.pos[1]); g, s.group = s.group, None; s.go(x, y, 7, lift=4, T=.09+.0013*d); s.events.append(dict(kind='swap', t=s.t+.01, x=x+s.here.x, y=s.tray)); s.wait(.03, False); s.col = COL[color]; s.pos[0] += 4; s.wait(.03, False); s.haste = True; s.group = g
    def draw(s, pts, color=None, speed=60, r=None, size=8, press=.96, text=False, over=False, lasts=None):
        """one unbroken stroke along these points; the hand slows into bends and corners. r = half the width of the line in cm (above 1.1 the chalk lies on its side). over = it may cross writing. lasts = it takes exactly so many seconds"""
        if color is not None and COL[color] != s.col: s.swap(color)
        if s.group: s._ink(pts)
        if not text and not over: s.claim('drawing', pts, .5)
        s.r = r or s.r; P = np.asarray(pts, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        if L[-1] < .02: P = np.array([P[0], P[0]+[.10, -.14]]); L = np.array([0, .17])
        m = max(6, int(L[-1]/.04)); q = np.linspace(0, L[-1], m); X, Y = np.interp(q, L, P[:, 0]), np.interp(q, L, P[:, 1]); sg = min(.10*size/8/.04*1.2, m/8)
        if m > 20: X2, Y2 = (gaussian_filter1d(a, sg, mode='nearest') for a in (X, Y)); w = np.clip(np.minimum(np.arange(m), m-1-np.arange(m))/(3*sg), 0, 1); X, Y = X*(1-w)+X2*w, Y*(1-w)+Y2*w
        h = m if text else max(2, int(.6*m)); s.go(X[0], Y[0], way=(X[:h], Y[:h])); s.nst += 1; dx, dy = np.gradient(X), np.gradient(Y); ds = np.hypot(dx, dy)+1e-9; k = gaussian_filter1d(np.abs(np.gradient(np.unwrap(np.arctan2(dy, dx))))/ds, 5); k0 = 1/(size*.42)
        v = speed*(k0/(k+k0))**.42*np.interp(np.arange(m), np.linspace(0, m-1, 7), [s.rnd.uniform(.93, 1.07) for _ in range(7)]); v = np.maximum(v, speed*.16); acc = speed**2/(.60*size); v[0] = speed*.22; v[-1] = speed*.30
        for i in range(1, m): v[i] = min(v[i], math.sqrt(v[i-1]**2+2*acc*ds[i]))
        for i in range(m-2, -1, -1): v[i] = min(v[i], math.sqrt(v[i+1]**2+2*acc*ds[i]))
        tt = np.r_[0, np.cumsum(ds[1:]*2/(v[1:]+v[:-1]))]
        if lasts: speed *= tt[-1]/lasts; tt *= lasts/tt[-1]
        n = max(3, int(tt[-1]*RATE)); u = np.linspace(0, tt[-1], n); x, y, S = np.interp(u, tt, X), np.interp(u, tt, Y), np.interp(u, tt, np.cumsum(ds)); vy = np.gradient(y)*RATE
        p = press*(1+.05*np.interp(u, np.linspace(0, tt[-1]+1e-6, 6), [s.rnd.uniform(-1, 1) for _ in range(6)]))-.05*np.clip(vy/speed, -.5, 1); p += .10*np.exp(-S/.35)*(s.r < 1); p *= 1-.32*np.exp(-(S[-1]-S)/.22) if S[-1] > .6 else 1
        t0 = s.t; a = s._emit(x, y, np.zeros(n), np.clip(p, .05, 1.2)); a[:, 11] = S; s.events.append(dict(kind='stroke', t=t0, dur=n/RATE, x=float(x[0])+s.here.x, y=float(y[0]), len=float(S[-1]), r=s.r, line=s._where())); return t0
    def sketch(s, shape, color=None, speed=None, r=None, quick=1., **k):
        """draw a shape or a coloured picture from kit.py, stroke after stroke; a shape without a colour comes out white. quick = 1.5 draws it half as fast again. Returns the moment it began"""
        out = []
        for c, S in kit.parts(shape):
            c = color or c or 'white'
            if COL[c] != s.col: s.swap(c)
            for p in S: n = sum(math.dist(a, b) for a, b in zip(p, p[1:])); out.append(s.draw(p, None, (speed or 84+min(110, n*1.2))*quick, r or .56, max(4, min(16, n*.3)), **k))
            S and s.drawn.append((next(q for q, i in COL.items() if i == s.col), len(S), out[-len(S)], s.t, s._where()))
        return out[0] if out else s.t
    def write(s, text, x, y, size, color=None, speed=None, r=None, slow=None, mid=False, colors=None, quick=1.):
        """handwrite a line; size = height of a small letter in cm (capitals are 1.8 times as high), y = the line it stands on. mid = x is its middle. slow = {letter number: speed factor}. colors = {letter number: colour}. Returns when each letter began"""
        if mid: x -= s.width(text, size)/2
        if color is not None and COL[color] != s.col: s.swap(color)
        r = r or .022*size+.20; speed = (speed or 100+9.6*size)*quick; s.pace = quick; T = {}; S = hand.write(text, x, y, size, slant=s.slant); s.claim(repr(text), [p for _, q in S for p in q])
        for i, p in S:
            c = (colors or {}).get(i)
            if c is not None and COL[c] != s.col: s.swap(c)
            k = (slow or {}).get(i, 1.); s.pace = quick*min(1., k)**.35; T.setdefault(i, s.draw(p, None, speed*k, r, size, text=True)); T[i] = min(T[i], s.events[-1]['t'])
        s.pace = 1.; s.text.append((text, T[min(T)], s.t, s.boxes[-1][2], s.group, size, s.here)); return T
    def width(s, text, size): """how wide a line will be, in cm"""; return max(a for _, q in hand.write(text, 0, 0, size, slant=s.slant) for a, _ in q)
    def wipe(s, speed=300):
        """a clean board: the camera steps back and the felt duster sweeps everything away, about five seconds. Then draw on"""
        P = np.concatenate([q[2] for q in s.boxes]+[np.array(t.box()).reshape(2, 2) for t in s.things if t.ink and t.on is s.here and not hasattr(t, 'gone')]); X0, Y0 = P.min(0); X1, Y1 = P.max(0); col = s.col; s.group = None; s.hold(); s.shot(0, 0, 290, .9) if s.hall else s.whole(T=.9); s.put_down(); s.down = False; s.wait(.35, False)
        HX, HY = 3.2, 13.; a, b = max(-114., X0-4+HX), min(114., X1+4-HX); top, bot = min(51.5, Y1+1.5-HY), max(-51.5, Y0-1.5+HY); n = 1 if top <= bot else int(math.ceil((top-bot)/(16 if s.hall else 21 if max(-X0, X1) < 104 else 16)))+1; ys = np.linspace(top, bot, n) if n > 1 else [(top+bot)/2]; turn = [float(np.clip((b if i % 2 else a)+(1 if i % 2 else -1)*(4+s.rnd.uniform(0, 7)), -114., 114.)) for i in range(n+1)]
        D = max(.50, (b-a)/speed); lap = .10; IN = OUT = .55; t0 = IN+.06; T = t0+n*D-(n-1)*lap+.05+OUT; u = np.arange(1, int(T*RATE)+1)/RATE; e = lambda t, d: ease((u-t)/d); far = 200.; X = np.full(len(u), -far)+(turn[0]+far)*e(0, IN); Y = np.full(len(u), float(ys[0]))+9*(1-e(0, IN))
        for i in range(n): t = t0+i*(D-lap); X += (turn[i+1]-turn[i])*e(t, D); Y += (ys[i+1]-ys[i])*e(t+D-lap/2-.21, .42) if i+1 < n else 0
        end = t0+n*D-(n-1)*lap; X += ((far if n % 2 else -far)-turn[n])*e(end+.05, OUT); Y += 6*e(end+.05, OUT); on = (u >= IN) & (u <= end+.04); Z = np.where(u < IN, 14*(1-e(0, IN))**1.4, 13*np.clip((u-end-.05)/.18, 0, 1)); Z[on] = 0
        vx = gaussian_filter1d(np.gradient(X)*RATE, .05*RATE); s.col = 8; q = s.t; A = s._emit(X, Y, Z, on.astype(float)); A[:, 6] = np.clip(-vx*.00030, -.15, .15); s.events += [dict(kind='pat', t=q+IN, x=turn[0]+s.here.x, y=float(ys[0])), dict(kind='wipe', t=q+IN, dur=end+.04-IN)]
        s.col = col; s._wiped(q+end); s.hold(q+end+.25); s.pos = np.array([float(np.clip(X0+30, -108, 108)), -150., 90.]); s.down = True; return q+end
    # --- the camera: keys are joined and smoothed, so a move starts just before the chalk does
    def cam(s, w, at=None, follow=0., off=(0, 0), yaw=0, pitch=0, roll=0, t=None, tight=0., deep=None): s.keys.append((s.t if t is None else t, w, at or (0, 0), follow, off, yaw, pitch, roll, tight, s.here.z if deep is None else deep))
    def hold(s, t=None): """stay on the present view until now"""; s.keys.append((s.t if t is None else t,)+(s.keys[-1][1:] if s.keys else (s.room.view[0], s.room.view[1:], 0., (0, 0), 0, 0, 0, 0., 0.)))
    def shot(s, x, y, w, T=.8, yaw=0, pitch=0):
        """a view w cm wide around (x, y); the move takes about T seconds, and the chalk goes on meanwhile"""
        s._to(*s._w(x, y), w, T, yaw, pitch)
    def _to(s, x, y, w, T, yaw=0, pitch=0, deep=None):
        """the same for a point of the room"""
        early = s._leave(); k = s.keys[-1] if s.keys else None; t = early or max(s.t-.08, k[0] if k else 0, s.rest); w = min(w, s.room.view[0]); x, y = s._in(x, y, w); q = s.text[-1] if s.text else None
        if q and s.t-q[2] < .3 and (np.abs(q[3]+(q[6].x, q[6].now)-(x, y)) > (.48*w, .48*w*9/16)).any(): t = max(t, s.t+.42)      # a word that will leave the picture is finished first
        s.hold(t); s.cam(w, at=(x, y), yaw=yaw, pitch=pitch, t=t+s._calm(x, y, w, T), deep=deep)
    def look(s, *what, T=.8, margin=1.3, yaw=0, pitch=0, least=70):
        """frame what will be drawn next: shapes, moving things, or (left, low, right, high); in a hall also whole boards by their number, L.look(1, 2)"""
        (x0, y0, x1, y1), z = s._frame(what, margin); s._to((x0+x1)/2, (y0+y1)/2, max(least, (x1-x0)*margin, (y1-y0)*margin*16/9), T, yaw, pitch, z)
    def whole(s, T=1.2): """step back until the whole room is there"""; w, x, y = s.room.view; t = s._leave() or s.t; s.hold(t); s.cam(w, at=(x, y), t=t+s._calm(x, y, w, T), deep=0.)
    # --- the parts of every clip
    def title(s, *lines, size=None, color='white', underline='yellow', width=112., top=50.):
        """the topic, one line or two: so close that the grains fly, then back along the word, then a line under it. width = 112 leaves the right side free for the drawing; width=212 uses the whole board"""
        if not all(isinstance(t, str) and '*' not in t for t in lines): raise ValueError("a title is plain text in one colour: L.title('Noise', 'cancelling'). Coloured words belong in the sentence")
        size = min(size or (18 if len(lines) == 1 else 13), *(width/s.width(t, 1) for t in lines))
        if size < 6.5: s.complain(f'TITLE: {max(lines, key=len)!r} is too long; two lines (title("Why do", "leaves fall?")), or width=212 for the whole board')
        if not s.rows: s.col = COL[color]                                # the film opens with the right chalk in the hand
        k = max(size, 9.); x = s.column; s._heading(' '.join(lines)); Y = s._stack(lines, x, top-1.82*size, size)[0]; y = Y[0]; far = (-20 if width < 150 else 0, 16, 206 if width < 150 else 240)
        if s.rows:                                                       # a second title, on a wiped board: from the wide view, without the first close-up
            s.shot(*far, 1.0); T = s.write(lines[0], x, y, size, color, quick=1.3)
        else:
            near = dict(at=s._w(0, y+.55*size), follow=1, off=(.10, -.10), yaw=-13, pitch=-5, roll=-2, tight=1); s.cam(1.45*k, t=0, **near); s.cam(1.45*k, t=s.t, **near)
            G = [q for i, q in hand.write(lines[0], x, y, size, slant=s.slant) if i == 0]; ink = sum(math.dist(a, b) for q in G for a, b in zip(q, q[1:])); T = s.write(lines[0], x, y, size, color, slow={0: max(.13, min(ink/1.15, 3.7*size)/(100+9.6*size)), 1: .62, **{i: 1.25 for i in range(3, 99)}}); t0 = min(T.values()); ks = sorted(T); n = len(ks); at = lambda f: T[ks[min(n-1, int(n*f))]]; q = float(np.clip((T[ks[min(1, n-1)]]-t0)/1.30, .62, 1.5))
            for a, w, off, yw, pt, rl, tg in ((.12, 1.45, (.10, -.10), -13, -5, -2, 1), (.70, 2.2, (.08, -.03), -13, -4.5, -1.8, 1), (1.35, 4.4, (.05, 0), -11, -4, -1.4, .7)): s.cam(w*k, **{**near, 'off': off, 'yaw': yw, 'pitch': pt, 'roll': rl, 'tight': tg}, t=t0+a*q)
            t2 = max(at(.25), t0+1.9, t0+1.35*q+.5); s.cam(6.4*k, **{**near, 'off': (.02, -.04), 'yaw': -7, 'pitch': -2.5, 'roll': -.7, 'tight': .3}, t=t2); t3 = max(s.t-.35, t2+.7); s.cam(far[2], at=s._in(*s._w(*far[:2]), far[2]), yaw=-2, t=t3)
            if len(lines) > 1 and t3+.25 > s.t: s.wait(t3+.25-s.t)       # the second line begins on the far left: the camera steps back first
        for t, y in zip(lines[1:], Y[1:]): s.write(t, x, y, size, quick=1.25)
        t3 = s.t; s.under = y-max(3.6, .36*size)
        if underline:
            last = s.boxes[-1][2]; x1 = last[:, 0].max(); low = last[(last[:, 1] < s.under+1.6)]
            if len(low): (x1 := low[:, 0].min()-2.6) if low[:, 0].min() > x+.45*(x1-x) else (s.__setattr__('under', last[:, 1].min()-2.6))      # the line stops before a letter that hangs down, or goes below it
            if s._gap(last, x-1, x1, s.under) < 1.3:                      # the line rises a little: it ends before a last letter that hangs down, or goes lower
                low = last[last[:, 1] < s.under+2.2+.012*(last[:, 0]-x)]; x1 = low[:, 0].min()-2.6 if len(low) and low[:, 0].min() > x+.45*(x1-x) else x1
                while s._gap(last, x-1, x1, s.under) < 1.5 and s.under > 5-s.ym: s.under -= .4
            s.line(x-1, x1, s.under, underline)
        s.wait(max(.12, t3-s.t)); s.rest = s.t+.40; return T                  # the finished title stands still for a moment
    def _rule(s, x0, x1, y): return [(x, y+.55*math.sin((x-x0)/70*2*math.pi)+.012*(x-x0)) for x in np.linspace(x0, x1, max(8, int((x1-x0)*2)))]
    def _gap(s, ink, x0, x1, y): """how near a line under them comes to the letters"""; return cKDTree(ink).query(s._rule(x0, x1, y))[0].min()
    def line(s, x0, x1, y, color='yellow'): """a line under something, drawn in one go"""; s.sketch([s._rule(x0, x1, y)], color, speed=190, r=.5)
    def underline(s, text, color='yellow'): """a line under words that are already on the board"""; P = np.asarray(next(q for q in reversed(s.boxes) if q[0].lower() == repr(text).lower())[2]); a, b, y = P[:, 0].min(), P[:, 0].max(), P[:, 1].min()-2.6; y = next((q for q in np.arange(y, y-4, -.4) if s._gap(P, a, b, q) > 1.35), y); s.line(a, b, y, color)
    def sentence(s, *lines, size=None, color='white', width=112., view='text', x=None, y=None, pause=0., quick=None):
        """the one short sentence, under the title, in two to four short lines. A line is a text or (text, colour); *stars* around a word make it yellow, *stars|blue* blue.
        Between the lines may stand something to do at that moment:  L.sentence('It moves', lambda: moon.orbit(60, 0), 'and falls.')
        view = 'text': the camera comes closer and steps back again; 'board': it stays wide, because something is moving on the other side; None: leave it alone. pause = a breath between the lines"""
        Q = []
        for q in lines:
            if callable(q): Q.append(q); continue
            t, c = (q, color) if isinstance(q, str) else q; o, cs = '', {}
            for plain, star, tint in re.findall(r'([^*]+)|\*([^*|]*)(?:\|(\w+))?\*', t):
                for ch in plain or star: cs[len(o)] = c if plain else tint or 'yellow'; o += ch
            Q.append((o, c, cs))
        W = [q for q in Q if not callable(q)]; n = len(W); base = s.under if s.under is not None else 40.; x = s.column if x is None else x; near = [q[2] for q in s.boxes if q[3] is None and q[0] != 'drawing']; most = min(11.5, width/max(s.width(t, 1) for t, _, _ in W)); quick = quick or float(np.clip(1.15+.017*sum(len(t) for t, _, _ in W), 1.35, 1.95))
        def place(z, tight=2.15):
            """the height of every line at this size: evenly spaced, as close as they may stand without a tail touching the letters below"""
            N = cKDTree(np.concatenate(near)) if near else None; v = base-2.6*z if y is None else y
            for _ in range(60):
                H, low, P = s._stack([q[0] for q in W], x, v, z, tight)
                if y is not None or N is None or N.query(P[::2])[0].min() > AIR(z): break
                v -= .4
            return H, low
        if size is None:
            def best(d):                                                 # the largest size that still fits above the tray
                S = [most*.96**i for i in range(24)]; a, b = 0, len(S)-1
                while a < b: m = (a+b)//2; a, b = (a, m) if place(S[m], d)[1] > -57 else (m+1, b)
                return S[a]
            size, close = best(2.36), 2.36
            if size < 6.2: size, close = max(size, min(6.2, best(2.15))), 2.15      # very little room: rather closer lines than small letters
        else: close = 2.15
        Y, low = place(size, close); i = 0
        if y is None and low > -57:                                      # room to spare: the lines stand further apart, and further from the title
            Y, low = next((q for q in (place(size, d) for d in (2.42, 2.28)) if q[1] > -56), (Y, low)); down = min(.35*(low+57), .55*size); Y = [v-down for v in Y]
        if size < 5.2: s.complain(f'TEXT: the sentence does not fit (letters of {size:.1f} cm, at least 5.2); '+('its longest line is too long: fewer words, or more and shorter lines' if most < 5.4 else 'there are too many lines for the room under the title: one line less, or a title of one line'))
        for q in Q:
            if callable(q): q(); continue
            if view == 'text' and i == 0:                                   # near, but every line except the last has to fit into this view
                a, b = Y[0]+1.9*size, Y[max(0, n-2)]-.95*size; w = max(128, 13.5*size, (a-b)/.472); v = (x+56, min(Y[0]-.1*size, b+.236*w), w); v = s._whole_words(*v) if s.hall else v; s.board(.8) if v[2] > 205 else s.shot(*v, .8, yaw=-3)
            elif view and i == (n-1 if view == 'text' else 0): s.board(1.4 if i else 1.)
            s.write(q[0], x, Y[i], size, None, colors=q[2], quick=quick); i += 1; pause and i < n and s.wait(pause)
        s.under = Y[-1]-.12*size
    def finish(s, still=2.1):
        """the chalk goes down, the whole room comes into view, and the picture stands still for a moment"""
        a = s.t; s.whole(1.4); s.put_down(); t = max([a+1.4]+[q.done for q in s.things]); s.wait(t-s.t+still); s.ended = True
    # --- everything on one timeline
    def _outside(s, F, P, C):
        """the chalk writes outside the picture: say where, in which line, and what to do about it"""
        off = lambda f, c: np.stack([(P[f, 0]-C[c, 0])/C[c, 2]/.46, (P[f, 1]-C[c, 1])/(C[c, 2]*9/16)/.45], -1)
        for g in np.split(F, np.flatnonzero(np.diff(F) > FPS/2)+1):
            o = off(g, g); k = int(np.abs(o).max(1).argmax()); f = g[k]; ax = int(np.abs(o[k]).argmax()); w = C[f, 2]; side = (('left', 'right'), ('down', 'up'))[ax][int(o[k, ax] > 0)]; e = [q for q in s.events if q['kind'] == 'stroke' and q['t'] <= f/FPS+.02]; still = abs(C[g[-1], 2]/C[g[0], 2]-1) < .02 and np.hypot(*(C[g[-1], :2]-C[g[0], :2])) < .03*w
            busy = next((f' (it writes {q[0]!r})' for q in s.text if q[1]-.1 <= f/FPS <= q[2]+.1), '')
            why = f'the view is too narrow; it needs a width of {math.ceil(w*np.abs(o).max()+2)} instead of {w:.0f}, or its middle further {side}' if still else f'the hand begins before the camera has arrived, or goes on after it left: L.wait({(g[-1]-g[0])/FPS+.2:.1f}) before this stroke, or before the camera move'
            warn(f"the chalk is out of the picture at {g[0]/FPS:.1f} s{busy}, too far {side}; {why}   [{e[-1]['line'] if e else '?'}]")
    def _small(s, ft):
        """labels that nobody can read on a phone"""
        for w, a, b, Q, own, size, _ in s.text:
            k = size*(own.state(ft[ft >= a])[3].max() if own and own.moves else 1)
            if k < 4.5: warn(f'{w!r} is small, letters of {k:.1f} cm; people on a phone need 5 or more')
    def build(s, path, meta=None, sigma=SMOOTH):
        A = np.concatenate(s.rows); n = len(A); T = n/RATE; s._collide(T); A[:, 3] = np.maximum(A[:, 3], 0); sm = lambda q, sec: gaussian_filter1d(q, sec*RATE, axis=0, mode='nearest')
        jump = np.abs(np.diff(A[:, 1], prepend=A[0, 1])) > 20; v = np.stack([np.gradient(A[:, 0]), np.gradient(A[:, 1])], 1)*RATE; v[jump | np.roll(jump, -1)] = 0; A[:, 9] = np.hypot(v[:, 0], v[:, 1])*(A[:, 3] > 0); vs = sm(np.clip(v, -160, 160), .05); u = np.arange(n)/RATE
        a = AXIS[None]+np.stack([-.0017*vs[:, 0]+.035*np.sin(u*.9), -.0017*vs[:, 1]+.03*np.sin(u*1.3+1), .02*np.sin(u*.7+2)], 1); lying = sm(((A[:, 4] > 1.1) & (A[:, 5]%16 < 7.5)).astype(float), .035)[:, None]; a = a*(1-lying)+np.array([.16, -.985, .10])*lying; a = a/np.linalg.norm(a, axis=1, keepdims=True)
        d = np.abs(A[:, 5]%16-8) < .5; a[d] = np.stack([A[d, 6], 0*A[d, 6], 0*A[d, 6]+1], 1); A[:, 6:9] = a                    # the duster keeps its angle here
        s.keys or s.whole(0); D = 4; tk = np.arange(0, n, D)/RATE; K = sorted(s.keys, key=lambda k: k[0]); kt = np.array([k[0] for k in K]); g = lambda f: np.interp(tk, kt, [f(k) for k in K]); fr = RATE/D; pen = A[::D, :2].copy(); hid = A[::D, 2] > 40
        if hid.any() and not hid.all(): i = np.arange(len(pen)); pen[hid] = np.stack([np.interp(i[hid], i[~hid], pen[~hid, j]) for j in (0, 1)], 1)
        air = np.flatnonzero(np.diff(np.r_[False, A[::D, 3] <= 0, False])).reshape(-1, 2)
        for a, b in air:                                            # between two strokes the camera already turns to where the chalk will land
            if 0 < a and b < len(pen) and b-a < fr: e = ease(np.linspace(0, 1.5, b-a))[:, None]; pen[a:b] = pen[a-1]*(1-e)+pen[b]*e
        soft, close = (gaussian_filter1d(pen, q*fr, axis=0, mode='nearest') for q in (.34, .085)); ti = g(lambda k: k[8])[:, None]; pen = soft*(1-ti)+close*ti; w = np.exp(g(lambda k: math.log(k[1]))); fo = g(lambda k: k[3]); X = fo*(pen[:, 0]+g(lambda k: k[4][0])*w)+(1-fo)*g(lambda k: k[2][0]); fy = fo*np.minimum(1, ti[:, 0]*1.25); Y = fy*(pen[:, 1]+g(lambda k: k[4][1])*w)+(1-fy)*g(lambda k: k[2][1])          # up and down it follows the hand only while it is close
        f = lambda q: gaussian_filter1d(q, sigma*fr, mode='nearest'); lw = f(np.log(w)); tj = ti[:, 0]; f2 = lambda q: f(q)*(1-tj)+gaussian_filter1d(q, .11*fr, mode='nearest')*tj; X, Y = f2(X), f2(Y); W = np.exp(lw)
        tip, on_ = A[::D, :2], A[::D, 3] > 0
        for Q, i, h in ((X, 0, 1), (Y, 1, 9/16)):                   # so close, the hand is faster than the camera: where the tip would leave the picture, the camera gives way
            for _ in range(8):
                e = np.where(on_, tip[:, i]-Q, 0)/(W*h); e = np.sign(e)*np.maximum(np.abs(e)-.37, 0)*(fo*ti[:, 0] > .02)
                if np.abs(e).max() < .004: break
                k = int(.10*fr); Q += gaussian_filter1d(maximum_filter1d(np.maximum(e, 0), 2*k+1)-maximum_filter1d(np.maximum(-e, 0), 2*k+1), .075*fr)*W*h
        drift = lambda a, b, c: a*np.sin(tk*b+c)
        X = X+W*(drift(.0018, .7, 0)+drift(.0011, 1.31, 2)); Y = Y+W*(drift(.0015, .83, 1)+drift(.0010, 1.57, 4)); yaw, pit, rol = (np.radians(f(g(lambda k, j=j: k[j]))) for j in (5, 6, 7)); kd = np.interp(np.log(W), [math.log(12), math.log(60), math.log(400)], [2.15, 1.55, 1.111]); ap = f(np.interp(np.log(W), [math.log(12), math.log(40), math.log(160), math.log(400)], [.17, .34, 1.6, 2.0]))
        nf = int(T*FPS); ft = np.arange(nf)/FPS; C = np.stack([np.interp(ft, tk, q) for q in (X, Y, W, yaw, pit, rol, ap, kd)], 1).astype(np.float32); pf = np.minimum((ft*RATE).astype(int), n-1); on = (A[pf, 3] > 0) & (np.abs(A[pf, 5]%16-8) > .5); bad = on & ((np.abs(A[pf, 0]-C[:, 0])/C[:, 2] > .46) | (np.abs(A[pf, 1]-C[:, 1])/(C[:, 2]*9/16) > .45))
        if bad.any(): s._outside(np.flatnonzero(bad), A[pf, :2], C)
        s._unseen(C, ft); s._small(ft)
        calm = np.maximum(np.hypot(np.gradient(C[:, 0]), np.gradient(C[:, 1]))/C[:, 2], np.abs(np.gradient(np.log(C[:, 2]))))*FPS < .02; q = np.flatnonzero(np.diff(np.r_[False, calm, False])).reshape(-1, 2); shots = [(a/FPS, b/FPS, *(float(k) for k in C[b-1, :3])) for a, b in q if b-a > .5*FPS]
        for word, a, b in s._cut(shots) if s.hall else []: warn(f'the edge of the picture cuts {word!r} in half, {a:.1f} to {b:.1f} s: a larger margin or another middle for that view, or L.board()')
        for q, most, what in ((np.abs(np.diff(C[:, 0], 2)/C[2:, 2])*FPS*FPS, 5., 'x'), (np.abs(np.diff(np.log(C[:, 2]), 2))*FPS*FPS, 2.4, 'w')):
            late = q[int(2.2*FPS):]
            if len(late) and late.max() > most: warn(f'the camera jerks at {late.argmax()/FPS+2.2:.1f} s; give that move more time (a larger T)')
        more = s._save(path, A, C, np.interp(ft, tk, f(g(lambda k: k[9]))))
        json.dump(dict(duration=nf/FPS, fps=FPS, room=s.room.name, sounds=s.room.sounds, events=s.events, text=[q[:3] for q in s.text], drawn=s.drawn, shots=shots, ended=s.ended, **more, **(meta or {})), open(path+'.json', 'w')); return T
