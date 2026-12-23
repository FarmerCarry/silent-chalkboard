"""The box of chalk, drawings that move, and boards that slide.
The timeline of a film is built on the class Stage.

    apple = L.thing('the apple')                a drawing that can move
    apple.sketch(kit.apple(62, 26, 26)); apple.fall(-34); L.until(apple)

    L.next()                                    in a hall: a fresh board. Behind the one in front hangs another; they change places
    L.next(beside=True)                         the fresh board next to this one, so that both can be compared
    L.look(1); L.look(1, 2); L.whole()          the camera looks back: at a board, at two, at all of them
    L.back(1)                                   board 1 comes down again, and the hand goes on there

In a hall every board is 240 x 130 cm with a (0, 0) of its own in its middle: x -116..116, y -61..61. Boards are numbered in the order in which they are written on."""
import atexit, json, math, sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
import kit

RATE, FPS = 480, 60                                         # pen samples and pictures per second
class Box(dict):
    def __missing__(s, c): raise KeyError(f"there is no {c!r} chalk in the box; there is {', '.join(s)}")
COL = Box(white=0, yellow=1, red=2, blue=3, green=4, orange=5, pink=6, violet=7)
WARN = []
def warn(text): """something to look at again; it does not stop the film"""; WARN.append(text); print('CHECK: '+text)
class Remarks:
    """what a check has to say against a film comes last, together and counted, where nobody misses it"""
    def __init__(s): s.out, s.kept, s.line = sys.stdout, [], ''; sys.stdout = s; atexit.register(s.tell)
    def __getattr__(s, name): return getattr(s.out, name)
    def write(s, text):
        *lines, s.line = (s.line+text).split('\n')
        for q in lines: s.kept.append(q) if q.startswith(('LAYOUT', 'TITLE', 'TEXT', 'CUT', 'CHECK')) else s.out.write(q+'\n')
    def tell(s):
        s.out.write(s.line); Q = sorted(dict.fromkeys(s.kept), key=lambda q: 'leaves the board' not in q); s.kept = []; sys.stdout = s.out
        if Q: print('\n'+'\n'.join(Q)+f"\n{len(Q)} remark{'s; begin at the top, the first is often the cause of others' if len(Q) > 1 else ''}", flush=True)
def ease(u): u = np.clip(u, 0, 1); return u*u*u*(10+u*(-15+6*u))         # the way a hand travels
def burst(u): u = np.clip(u, 0, 1); return 1-(1-u)**3                      # thrown: fast at once, then slower and slower
def steady(t, T, ramp=.45):
    """0..1 in T seconds at an even speed, with a soft start and a soft stop"""
    r = min(ramp, T/2.01); t = np.clip(t, 0, T); v = 1/(T-r); return np.where(t < r, .5*v*t*t/r, np.where(t < T-r, v*(t-r/2), 1-.5*v*(T-t)**2/r))
def turned(x, y, a): c, s = np.cos(a), np.sin(a); return x*c-y*s, x*s+y*c
def main_color(s): """the colour a thing has most of"""; return max(s.tint, key=s.tint.get) if s.tint else 0

class Room:
    """what a script has to know about a room, from its settings: the widest view, how far the photograph of the room reaches, and its boards"""
    def __init__(s, path, name):
        s.name = name; v = {}; s.columns = []
        for ln in open(path, encoding='utf-8'):
            q = ln.split('#')[0].split()
            if q and q[0] == 'column': s.columns.append((float(q[1]), 'empty' in q))
            elif q: v[q[0]] = q[1:]
        s.view, s.plate = (tuple(map(float, v[k])) for k in ('view', 'plate')); s.sounds = v.get('sounds', [])

# --- boards that slide. Two hang in every frame, one behind the other; the lower one is where the hand writes
LIFT, RAIL, PUSH = 68., 3.2, 2.2                            # how far below or above the middle they rest; from one rail to the next; seconds that a push takes
def _push(soft=.14):
    """the way of a pushed board, 0..1: a heavy start, a long run, nearly stopped by hand, the last bit against the rubber"""
    u = np.arange(0, PUSH+.5, 1/RATE); p = u/PUSH; v = np.where(p < .30, np.sin(np.pi/2*np.clip(p/.30, 0, 1))**2, soft+(1-soft)*np.cos(np.pi/2*np.clip((p-.62)/.38, 0, 1))**2)*(p < 1); y = np.cumsum(v); q = np.maximum(u-PUSH, 0); return u, y/y[-1]+.0022*np.sin(2*np.pi*6.5*q)*np.exp(-q/.07)
WAY = _push()

class Slate:
    """one board: where it hangs, what stands on it, and when it slides"""
    def __init__(s, i=0, x=0., y=0., z=0.): s.i, s.x, s.z, s.start, s.now = i, x, z, y, y; s.slides = []; s.boxes = []; s.under = None; s.column = -106.; s.number = None; s.wiped = []
    def height(s, t):
        """how high its middle hangs at the moments t"""
        y = np.full(np.shape(t), s.start, float)
        for t0, a, b in s.slides: y = np.where(t >= t0, a+(b-a)*np.interp(np.asarray(t)-t0, *WAY), y)
        return y

class Thing:
    """a drawing of its own that can move. Draw it with the same words as the board (sketch, draw, write), then send it off.
    Every move starts now, or at the moment `at`, and goes on while the hand works on something else; .done = when the last one ends.
    It turns, grows and travels around its middle: the middle of the first shape that was drawn in it, or the point given with L.thing(name, around=(x, y))."""
    def __init__(s, L, n, name): s.L, s.n, s.name, s.mid, s.ink, s.moves, s.done, s.trails, s.tint, s.born, s.on = L, n, name or f'drawing {n}', None, [], [], 0., [], {}, None, None
    # --- drawing it
    def _mine(s, f, shape_or_text, *a, **k):
        s.L.group, old = s, s.L.group
        try: r = f(shape_or_text, *a, **k)
        finally: s.L.group = old
        s.born = s.L.t if s.born is None else s.born; return r
    def sketch(s, shape, *a, **k):
        if s.mid is None: x0, y0, x1, y1 = kit.size(shape); s.mid = ((x0+x1)/2, (y0+y1)/2)
        return s._mine(s.L.sketch, shape, *a, **k)
    def draw(s, pts, *a, **k):
        if s.mid is None: x0, y0, x1, y1 = kit.size([pts]); s.mid = ((x0+x1)/2, (y0+y1)/2)
        return s._mine(s.L.draw, pts, *a, **k)
    def fill(s, shape, *a, **k):
        if s.mid is None: x0, y0, x1, y1 = kit.size(shape[:1]); s.mid = ((x0+x1)/2, (y0+y1)/2)
        return s._mine(s.L.fill, shape, *a, **k)
    def write(s, text, x, y, size, *a, **k):
        if s.mid is None: s.mid = (x+s.L.width(text, size)/2, y+size*.6)
        return s._mine(s.L.write, text, x, y, size, *a, **k)
    # --- where it is
    def state(s, t):
        """shift x, shift y, angle, size, strength, width, height at the moments t"""
        t = np.atleast_1d(np.asarray(t, float)); o = [np.zeros(len(t)) for _ in range(3)]+[np.ones(len(t)) for _ in range(4)]
        for t0, T, f in s.moves:
            q = f(np.clip(t-t0, 0, T))
            for i in range(3): o[i] = o[i]+q[i]
            for i in range(3, 7): o[i] = o[i]*q[i]
        return o
    def matrix(s, t):
        dx, dy, a, k, al, w, h = s.state(t); cx, cy = s.mid or (0, 0); c, n = k*np.cos(a), k*np.sin(a); return np.stack([c*w, -n*h, n*w, c*h, cx+dx-(c*w*cx-n*h*cy), cy+dy-(n*w*cx+c*h*cy), al, 0*al], 1)
    def middle(s, t=None):
        """where its middle is now, or at the moment t"""
        if s.mid is None: raise ValueError(f'nothing is drawn in {s.name!r} yet: draw it with .sketch(...) before it moves')
        dx, dy = s.state(s.L.t if t is None else t)[:2]; return s.mid[0]+float(dx[0]), s.mid[1]+float(dy[0])
    def passes(s, x, y):
        """the moment when its middle comes closest to a point on its way: for a word, a hit or another drawing that belongs there"""
        if not s.moves: raise ValueError(f'{s.name!r} does not move yet: give it its way first, then ask when it passes')
        t = np.arange(min(a for a, _, _ in s.moves), max(a+d for a, d, _ in s.moves)+.005, .01); dx, dy = s.state(t)[:2]; return float(t[np.argmin(np.hypot(s.mid[0]+dx-x, s.mid[1]+dy-y))])
    def box(s, t=None):
        """left, low, right, high edge of its ink, now or at the moment t"""
        if not s.ink: raise ValueError(f'nothing is drawn in {s.name!r} yet: draw it with .sketch(...) first')
        P = np.concatenate(s.ink); m = s.matrix(s.L.t if t is None else t)[0]; X, Y = m[0]*P[:, 0]+m[1]*P[:, 1]+m[4], m[2]*P[:, 0]+m[3]*P[:, 1]+m[5]; return float(X.min()), float(Y.min()), float(X.max()), float(Y.max())
    def _when(s, at):
        """the start of a move: now, or the second `at` of the film; never before the thing is drawn"""
        if s.mid is None or s.born is None: raise ValueError(f'nothing is drawn in {s.name!r} yet: draw it with .sketch(...) before it moves')
        t = s.L.t if at is None else float(at)
        if t >= getattr(s, 'gone', 1e9): raise ValueError(f'{s.name!r} cannot move at {t:.1f} s: it was wiped away at {s.gone:.1f} s')
        if t < min(5, s.born-.05): raise ValueError(f'{s.name!r} cannot move at {t:.1f} s: it is drawn only at {s.born:.1f} s. at= counts from the beginning of the film; at=L.t+{max(.1, t):.1f} means that long from now')
        return max(t, s.born)
    def _move(s, T, f, at, kind='slide', loud=1.):
        t0 = s._when(at)
        o = lambda u: (0*u, 0*u, 0*u)+(1+0*u,)*4; s.moves.append((t0, T, lambda u: tuple(b if a is None else a for a, b in zip((tuple(f(u))+(None,)*7)[:7], o(u))))); s.done = max(s.done, t0+T); loud and s.L.events.append(dict(kind=kind, t=t0, dur=T, thing=s.n, gain=loud, line=s.L._where())); return s
    # --- moving it
    def slide(s, dx, dy=0, T=None, at=None, even=False, sudden=False):
        """glide by so many cm; even = at one speed instead of soft at both ends; sudden = thrown: fast at once, then slower"""
        T = T or .5+math.hypot(dx, dy)/48; e = (lambda u: steady(u, T, .12)) if even else (lambda u: (burst if sudden else ease)(u/T)); return s._move(T, lambda u: (dx*e(u), dy*e(u)), at)
    def to(s, x, y, T=None, at=None, even=False, sudden=False): """glide until its middle is at (x, y)"""; a, b = s.middle(s._when(at)); return s.slide(x-a, y-b, T, at, even, sudden)
    def fall(s, floor, at=None, g=240., bounce=.30):
        """let go: it drops faster and faster until its lowest point touches the height `floor`, lands with a thud and a little dust, and bounces once or twice"""
        t0 = s._when(at); x0, y0, x1, _ = s.box(t0); h = y0-floor
        if h < 1: raise ValueError(f'it cannot fall: its lowest point is at y = {y0:.0f}, the floor at {floor:.0f}')
        T0 = math.sqrt(2*h/g); parts = [(0., T0, h, 0.)]; t, v = T0, g*T0*bounce; w = (x1-x0)
        while v > 14 and len(parts) < 4: parts.append((t, 2*v/g, 0., v)); t += 2*v/g; v *= bounce
        def f(u):
            y = np.full(len(u), -h)
            for a, T, hh, v0 in parts: on = (u >= a) & (u < a+T); q = u[on]-a; y[on] = -h+hh+v0*q-.5*g*q*q
            return 0*u, y
        s._move(t+.02, f, t0, kind='fall', loud=.8); x = (x0+x1)/2
        for i, (a, *_) in enumerate(parts[1:]+[(t,)]): s._puff(t0+a, x, floor, w, [1., .3, .1, .05][i]); s.L.events.append(dict(kind='land', t=t0+a, x=x+s.on.x, y=floor, hard=[1., .30, .12, .06][i], line=s.L._where()))
        return s
    def _puff(s, t, x, y, w, k): s.L.puffs.append((t, x, y, w, main_color(s)+4096*s.on.i, k))
    def orbit(s, cx, cy, turns=1., T=6., at=None, face=True, trail=None, delay=None):
        """go round the point (cx, cy); turns < 0 = clockwise. face = it keeps the same side towards the centre (so an arrow drawn on it turns along). trail = a colour: dashes stay behind on the board"""
        t0 = s._when(at); x, y = s.middle(t0); X, Y = x-cx, y-cy; A = 2*math.pi*turns
        def f(u): p = A*steady(u, T); a, b = turned(X, Y, p); return a-X, b-Y, (p if face else 0*p)
        u = np.linspace(0, T, 2000); s._move(T, f, at); trail and s.trail(trail, t0, float(np.interp(1/abs(turns), steady(u, T), u)) if abs(turns) > 1.02 else T, delay); return s          # the second round finds the dashes of the first
    def along(s, stroke, T=None, at=None, turn=False, trail=None):
        """its middle follows any stroke from the kit, from where it is now; turn = it leans into the bends"""
        P = np.asarray(kit.strokes(stroke)[0], float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; T = T or .5+L[-1]/48; t0 = s._when(at); D = gaussian_filter1d(P, 3, axis=0, mode='nearest'); th = np.unwrap(np.arctan2(*np.gradient(D, axis=0).T[::-1]))
        def f(u): q = L[-1]*steady(u, T); return np.interp(q, L, P[:, 0])-P[0, 0], np.interp(q, L, P[:, 1])-P[0, 1], (np.interp(q, L, th)-th[0] if turn else 0*q)
        s._move(T, f, at); trail and s.trail(trail, t0, T); return s
    def spin(s, degrees=360, T=None, at=None, even=False, sudden=False): """turn around its own middle; degrees < 0 = clockwise"""; T = T or .5+abs(degrees)/200; e = (lambda u: steady(u, T)) if even else (lambda u: (burst if sudden else ease)(u/T)); return s._move(T, lambda u: (None, None, math.radians(degrees)*e(u)), at, loud=.5)
    def swing(s, x, y, degrees, T=6., period=2., at=None, fades=0.):
        """a pendulum: it hangs from (x, y), was drawn at one end of its swing, and swings `degrees` over to the other side and back. fades = how much of the swing is lost by the end, 0 to 1"""
        a, b = s.middle(s._when(at)); X, Y = a-x, b-y; H = math.radians(degrees)/2
        def f(u): p = H*(1-np.cos(2*math.pi*u/period)*(1-fades*u/T)); q, w = turned(X, Y, p); return q-X, w-Y, p
        return s._move(T, f, at, loud=.6)
    def shake(s, size=.6, T=2., rate=9., at=None): """tremble: heat, sound, an engine"""; return s._move(T, lambda u: (size*np.sin(2*math.pi*rate*u)*np.minimum(1, np.minimum(u, T-u)/.25), size*.6*np.sin(2*math.pi*rate*1.31*u+1)*np.minimum(1, np.minimum(u, T-u)/.25)), at, loud=.5)
    def scale(s, k, T=.9, at=None, sudden=False): """grow (k > 1) or shrink (k < 1) around its middle; sudden = like an explosion"""; return s._move(T, lambda u: (None, None, None, np.exp(math.log(k)*(burst if sudden else ease)(u/T))), at, loud=.4)
    def stretch(s, width=1., height=1., T=.9, at=None, sudden=False):
        """squeeze or pull it in one direction only: stretch(.2) folds a wing, stretch(height=1.6) pulls a spring, stretch(-1) turns a page over. Its own directions: they turn along with it"""
        if not width*height: raise ValueError('stretch(0) leaves nothing to see; .05 is as flat as a line')
        e = lambda u: (burst if sudden else ease)(u/T); return s._move(T, lambda u: (None,)*5+(1+(width-1)*e(u), 1+(height-1)*e(u)), at, loud=.4)
    def beat(s, width=1., height=1., T=4., period=1., at=None):
        """swell or shrink to this size and back, again and again: a heart beat(1.12, 1.12), lungs beat(1.3, 1.15, period=4), a pair of wings beat(.3, period=.4)"""
        n = max(1, round(T/period)); T = n*period; e = lambda u: .5-.5*np.cos(2*math.pi*u/period); return s._move(T, lambda u: (None,)*5+(1+(width-1)*e(u), 1+(height-1)*e(u)), at, loud=.4)
    def fade(s, T=.8, at=None):
        """be blown away: a breath, a little dust, and the chalk is gone"""
        t0 = s._when(at); s._move(T, lambda u: (None, None, None, None, 1-ease(u/T)), at, loud=0); x0, y0, x1, y1 = s.box(t0); w, h = x1-x0, y1-y0
        for i in range(3): s._puff(t0+.10+.09*i, (x0+x1)/2, y0+h*(.2+.3*i), .8*w, .12*min(1., (w+2)/24))
        s.L.events.append(dict(kind='blow', thing=s.n, t=t0, dur=T+.25, x=(x0+x1)/2+s.on.x, y=(y0+y1)/2, line=s.L._where())); return s
    def trail(s, color='white', start=None, T=None, delay=None, on=3.4, off=2.8, r=.30):
        """dashes left behind on the board along the way of its middle, from `start` for T seconds"""
        t0 = s.L.t if start is None else start; T = T or s.done-t0; u = np.arange(0, T+1e-6, 1/240); dx, dy = s.state(t0+u)[:2]; P = np.stack([s.mid[0]+dx, s.mid[1]+dy], 1); D = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; x0, y0, x1, y1 = kit.size([s.ink[0]]) if s.ink else (0, 0, 8, 8); late = (max(x1-x0, y1-y0)/2+1.2) if delay is None else delay; a = 0.
        while a+on*.6 < D[-1]:
            q = np.linspace(a, min(a+on, D[-1]), 7); t = np.interp(np.minimum(q+late, D[-1]), D, u)+t0+np.linspace(0, .05, 7); s.L.nst += 1; s.L.ticks.append((t, np.interp(q, D, P[:, 0]), np.interp(q, D, P[:, 1]), COL[color]+4096*s.on.i, s.L.nst, r)); s.L.events.append(dict(kind='dash', t=float(t[0]), dur=float(t[-1]-t[0]), x=float(P[np.searchsorted(D, min(q[0], D[-1])), 0])+s.on.x, y=0.)); a += on+off
        s.trails.append(P); return s

class Stage:
    """the boards of a room and everything that moves on them. A timeline (Clip, Lesson) brings t, pos, keys, events, text, _emit, go, wait, until, hold, cam and _where"""
    def _stage(s, room, xm, ym, tray, reach, gap):
        """xm, ym = how far the ink may go; tray = the height of the chalk ledge; reach = how far left and right the hand lays the chalk down; gap = the room between two things"""
        s.room, s.xm, s.ym, s.tray, s.reach, s.gap = room, xm, ym, tray, reach, gap; s.things, s.ticks, s.puffs = [], [], []; s.flat, s.jumps = [], []; s.group = None; s.down = False; s.rest = 0.; s.auto = None; s.glance = 0; s.asked = False; s.hall = bool(room.columns); s.slates = []
        for k, (x, empty) in enumerate(room.columns): i = 2*k; s.slates += [Slate(i, x, -LIFT+(28. if empty and not k else 0.), 0.), Slate(i+1, x, LIFT-(9. if empty and k else 0.), -RAIL)]; s.slates[-1].empty = s.slates[-2].empty = empty       # what hangs there for the eye only rests where the last lecture left it
        s.slates = s.slates or [Slate()]; s.here = next(q for q in s.slates if not getattr(q, 'empty', False)); s.here.number = 1; s.sheets = [s.here]; s.pages = [(0., s.here, {})]
    boxes = property(lambda s: s.here.boxes, lambda s, v: setattr(s.here, 'boxes', v)); under = property(lambda s: s.here.under, lambda s, v: setattr(s.here, 'under', v)); column = property(lambda s: s.here.column, lambda s, v: setattr(s.here, 'column', v))
    def _w(s, x, y): """a point of the present board, in the room"""; return x+s.here.x, y+s.here.now
    def _tag(s): """drawing and board, as the engine wants them told beside the colour"""; return (16*s.group.n if s.group and s.col < 8 else 0)+4096*s.here.i
    def _in(s, x, y, w):
        """move the middle of a view until the photograph of the room fills it"""
        P, px, py = s.room.plate; mx, my = max(0, P/2-3-w/2), max(0, (P-w)*9/32-2); return float(np.clip(x, px-mx, px+mx)), float(np.clip(y, py-my, py+my))
    ADVICE = ''; DRAWING = Thing; KEEP = False
    # --- things
    def thing(s, name=None, around=None):
        """a new drawing that can move. around = the point (x, y) which it turns, grows and travels around: the foot of a plant, the joint of a wing. Else it is the middle of its first shape"""
        s.things.append(s.DRAWING(s, len(s.things)+1, name)); s.things[-1].mid = around and (float(around[0]), float(around[1])); return s.things[-1]
    def fill(s, shape, color=None, r=2.2, press=.52, speed=75, quick=1.):
        """a closed outline filled with the side of the chalk, grainy and strong; press=.12 is a haze: L.fill(circle(64, 20, 9), 'white')"""
        x0, y0, x1, y1 = kit.size(shape[:1]); r = min(r, (y1-y0)/4); inside = kit.within(shape); out = []; y = y1-r*1.05
        while y > y0+r*.6:
            X = [x for x in np.arange(x0, x1, .2) if inside(x, y) and inside(x, y+r*.55) and inside(x, y-r*.55)]
            if len(X) > 4: a, b = min(X)+r*.55, max(X)-r*.55; b > a and out.append([(a, y), (b, y+r*.16)] if len(out) % 2 == 0 else [(b, y), (a, y-r*.16)])
            y -= r*1.55
        if color is not None and COL[color] != s.col: s.swap(color)
        t = s.t; keep = s.r; [s.draw(p, speed=speed*quick, r=r, size=8, press=press, over=True) for p in out]; s.flat.append((t, s.t)); s.r = keep if s.KEEP else s.r; out and s.drawn.append((next(q for q, i in COL.items() if i == s.col)+', softly', len(out), t, s.t, s._where()))
    def _ink(s, pts):
        """this stroke belongs to a drawing that can move"""
        g = s.group; g.on = g.on or s.here; g.tint[s.col] = g.tint.get(s.col, 0)+sum(math.dist(a, b) for a, b in zip(pts, pts[1:])); P = np.asarray(pts, float).reshape(-1, 2)
        if g.on is not s.here: raise ValueError(f'{g.name!r} is on board {g.on.number}; L.back({g.on.number}) goes there first')
        if g.moves: m = g.matrix(s.t)[0]; k = m[0]*m[3]-m[1]*m[2]; Q = P-m[4:6]; P = np.stack([(m[3]*Q[:, 0]-m[1]*Q[:, 1])/k, (-m[2]*Q[:, 0]+m[0]*Q[:, 1])/k], 1)
        g.ink.append(P)
    def put_down(s):
        """lay the chalk on the ledge, out of the picture: for a moment that belongs to the drawing alone. The next stroke picks it up again"""
        if s.down: return
        s.go(float(np.clip(s.pos[0]+12, -s.reach, s.reach)), s.tray, 5, lift=8, T=.45); s.events.append(dict(kind='drop', t=s.t, x=float(s.pos[0])+s.here.x, y=s.tray)); s.wait(.06, False); s.pos = np.array([s.pos[0], -150., 90.]); s.jumps.append(s.t); s.down = True; s.wait(.02)
    def _pick(s, x): """take the chalk up again, near the place where it is wanted"""; q = float(np.clip(x+12, -s.reach, s.reach)); s.down = False; s.pos = np.array([q, s.tray, 5.]); s.jumps.append(s.t); s.events.append(dict(kind='pick', t=s.t+.04, x=q+s.here.x, y=s.tray)); s.wait(.10, False)
    def _wiped(s, t):
        """the board is clean from the moment t on"""
        for g in s.things: g.on is s.here and not hasattr(g, 'gone') and setattr(g, 'gone', t)
        s.boxes = []; s.under = None; s.here.wiped.append(t)
    # --- boards
    def board(s, T=1.1): """step back until the writing surface fills the picture"""; s.shot(0, 0, 2*s.xm+18, T)
    def next(s, beside=False, name=None):
        """go on on a fresh board. The one behind comes down and this one goes up; when both of a pair are full, the hand moves on to the pair beside it. beside = the board next to this one, without sliding: for comparing. name = what this chapter is called, for a board without a heading.
        When all four are full, the oldest comes down and is wiped. Returns the number of the new board"""
        s._hall('L.next()'); a = s.here; free = [q for q in s.slates if not q.empty and q.number is None]; mate = [q for q in free if q.x == a.x]; other = sorted((q for q in free if q.x != a.x), key=lambda q: (abs(q.x-a.x), q.now)); b = ((other or mate) if beside else (mate or other) or [None])[0] if free else None; old = b is None
        if old: b = min((q for q in s.slates if not q.empty), key=lambda q: q.number)
        t = s.t; s._turn(b); s.sheets.append(b); b.number = len(s.sheets); s.pages.append((t, b, dict(name=name) if name else {})); old and s.wipe(); return b.number
    def _heading(s, text): """what the present board is about: the name of its chapter"""; s.pages[-1][2].setdefault('name', text)
    def back(s, k):
        """board k comes back to where the hand can reach it, and the hand goes on there"""
        s._hall('L.back()'); s._turn(s._sheet(k)); return k
    def _hall(s, what):
        if not s.hall: raise ValueError(f"{what} needs a room with several boards: META = dict(..., room='hall'). In a room with one board, L.wipe() makes space")
    def _sheet(s, k):
        s._hall('a board number')
        if not 1 <= k <= len(s.sheets): raise ValueError(f"there is no board {k} yet; so far {len(s.sheets)} {'is' if len(s.sheets) == 1 else 'are'} in use")
        b = s.sheets[k-1]
        if b.number != k: raise ValueError(f'board {k} was wiped at {b.wiped[-1]:.0f} s; board {b.number} is there now')
        return b
    def _glance(s):
        """a look back at whole boards, or at the whole hall, lasts a second, however soon the next view or board is asked for"""
        if s.glance and s.glance == len(s.keys): s.glance = 0; s.until(s.keys[-1][0]+1.9)
    def _turn(s, b):
        """the board b becomes the one that the hand writes on. Where it hangs above, it is pulled down, and the other one of the pair goes up"""
        s._glance()
        if b is s.here: return
        if b.now < 0: s.wait(.3)                                     # the camera is about to leave: the last stroke is seen to its end
        x, y = s._w(*s.pos[:2])
        s.pos[2] += s.here.z-b.z
        if b.now < 0: s.hold(); s.here = b; s.pos[:2] = x-b.x, y-b.now; a = s.t; s.cam(250, at=s._in(b.x, b.now, 250), t=a+1.1); s.auto = (len(s.keys), s.nst); s.wait(.4); return
        a = next(q for q in s.slates if q.x == b.x and q is not b); w = min(430., s.room.view[0]); s.hold(); s.cam(w, at=s._in(b.x, -8, w), t=s.t+1.); s.put_down(); t0 = s.t+.02; s.here = b; end = t0+.14+PUSH
        for q, to, late in ((a, LIFT, 0.), (b, -LIFT, .14)): q.slides.append((t0+late, q.now, to)); far = abs(to-q.now); q.now = to; s.events.append(dict(kind='stop', t0=t0+late+PUSH, x=q.x, v=round(float((WAY[1][int(PUSH*RATE)-1]-WAY[1][int(PUSH*RATE)-2])*RATE*far), 1)))
        t = np.arange(0, end-t0, 1/60); s.events.append(dict(kind='board', t0=t0, t1=end, x=b.x, speed=[round(float(v), 1) for v in np.gradient(np.interp(t, *WAY))*60*2*LIFT], travel=2*LIFT, line=s._where())); s.until(end); s.hold(end-.55); s.cam(250, at=s._in(b.x, b.now, 250), t=end+.4); s.auto = (len(s.keys), s.nst)
    def _calm(s, x, y, w, T):
        """in a hall the ways are long: a camera move takes at least as long as the eye needs to follow it"""
        if not s.hall or not s.keys: return T
        s.glance = len(s.keys)+1 if s.asked or w >= s.room.view[0] else 0; s.asked = False
        _, v, (a, b), follow = s.keys[-1][:4]; a, b = s._w(*s.pos[:2]) if follow else (a, b); return max(T, .76*abs(math.log(w/v)), .62*math.hypot(x-a, y-b)/math.sqrt(w*v))
    def _leave(s):
        """when a camera move may begin. Straight after a change of boards the next view replaces the one that the change would have taken by itself"""
        s._glance(); k, s.auto = s.auto, None
        if k and k == (len(s.keys), s.nst): s.keys.pop(); return s.keys[-1][0]
    def _frame(s, what, margin):
        """left, low, right, high of shapes, moving things, or whole boards, in the room; and how deep they hang"""
        B, z = [], []; s.asked = any(isinstance(q, int) for q in what)
        for q in what:
            if isinstance(q, int): b = s._sheet(q); B.append((b.x-124/margin, b.now-69/margin, b.x+124/margin, b.now+69/margin)); z.append(b.z); continue
            b = q.on or s.here if isinstance(q, Thing) else s.here; x0, y0, x1, y1 = q.box() if isinstance(q, Thing) else q if isinstance(q, tuple) and len(q) == 4 and not isinstance(q[0], (list, tuple, str)) else kit.size(q); B.append((x0+b.x, y0+b.now, x1+b.x, y1+b.now)); z.append(b.z)
        return (*(min(b[i] for b in B) for i in (0, 1)), *(max(b[i] for b in B) for i in (2, 3))), sum(z)/len(z)
    # --- checks
    def _there(s, q, t): """does this text stand on its board at the moment t?"""; return q[1] <= t and not any(q[2] <= w <= t for w in q[6].wiped)
    def _whole_words(s, x, y, w):
        """widen a view of the present board until its edges cut no word in half"""
        P = [np.asarray(q[3]) for q in s.text if q[6] is s.here and not q[4] and s._there(q, s.t)]
        for _ in range(12):
            h = w*9/32; cut = [p for p in P if 0 < ((abs(p[:, 0]-x) < w/2-1.5) & (abs(p[:, 1]-y) < h-1.5)).mean() < .995]
            if not cut: break
            x0, x1 = min(x-w/2, *(p[:, 0].min()-5 for p in cut)), max(x+w/2, *(p[:, 0].max()+5 for p in cut)); y0, y1 = min(y-h, *(p[:, 1].min()-4 for p in cut)), max(y+h, *(p[:, 1].max()+4 for p in cut)); w = max(x1-x0, (y1-y0)*16/9); x, y = (x0+x1)/2, (y0+y1)/2
        return x, y, w
    def _cut(s, shots, least=.9):
        """words of the present board that the edge of a resting picture cuts in half"""
        out = []
        for a, b, X, Y, W in shots:
            if b-a < least: continue
            for word, t0, t1, P, own, _, on in s.text:
                if own or t1 > b or any(t1 < q < a+.5 for q in on.wiped): continue
                dx, dy = X-on.x, Y-float(on.height(b)); P = np.asarray(P); part = float(((abs(P[:, 0]-dx) < W/2-1.5) & (abs(P[:, 1]-dy) < W*9/32-1.5)).mean())
                if .004 < part < .998 and min(116, dx+W/2) > max(-116, dx-W/2) and abs(dx) < 116 and abs(dy) < 70: out.append((word, round(a, 1), round(b, 1)))          # of a neighbouring board anything may be cut
        return out
    def _collide(s, T):
        """moving things stay on their board and do not run over the words"""
        for g in s.things:
            if not g.ink or not g.moves: continue
            P = np.concatenate(g.ink)[::4]; ts = np.unique(np.concatenate([np.linspace(a, a+d, max(3, int(d*12))) for a, d, _ in g.moves])); told = set()
            for t, m in zip(ts, g.matrix(ts)):
                if t > min(T, getattr(g, 'gone', 1e9)) or m[6] < .1: continue
                X, Y = m[0]*P[:, 0]+m[1]*P[:, 1]+m[4], m[2]*P[:, 0]+m[3]*P[:, 1]+m[5]
                if 'edge' not in told and (np.abs(X).max() > s.xm+2 or np.abs(Y).max() > s.ym+2): told.add('edge'); s.problems[(g.name, 'edge')] = f'LAYOUT: {g.name} moves off the board at {t:.1f} s (x {X.min():.0f} to {X.max():.0f}, y {Y.min():.0f} to {Y.max():.0f}; free: x {-s.xm} to {s.xm}, y {-s.ym} to {s.ym})'
                for q in s.text:
                    w, Q = q[0], np.asarray(q[3])
                    if q[4] or w in told or q[6] is not g.on or not s._there(q, t): continue                # a word that is written on a moving thing moves along
                    if X.min()-1 < Q[:, 0].max() and Q[:, 0].min() < X.max()+1 and Y.min()-1 < Q[:, 1].max() and Q[:, 1].min() < Y.max()+1 and min(np.hypot(Q[::2, 0]-u, Q[::2, 1]-v).min() for u, v in zip(X[::2], Y[::2])) < 1.: told.add(w); s.problems[(g.name, w)] = f'LAYOUT: {g.name} runs over {w!r} at {t:.1f} s'
    def _unseen(s, C, ft):
        """a movement that nobody sees"""
        for g in s.things:
            if not g.ink or not g.moves: continue
            f = np.flatnonzero(np.any([(ft >= a) & (ft <= a+d) for a, d, _ in g.moves], 0) & (ft < getattr(g, 'gone', 1e9)))
            if len(f) < 3: continue
            P = np.concatenate(g.ink); P = P[::max(1, len(P)//80)]; m = g.matrix(ft[f]); X, Y = (m[:, i:i+1]*P[:, 0]+m[:, i+1:i+2]*P[:, 1]+m[:, j:j+1] for i, j in ((0, 4), (2, 5))); fast = np.hypot(np.gradient(X, axis=0), np.gradient(Y, axis=0)).mean(1)*FPS > 2; X = X+g.on.x; Y = Y+g.on.height(ft[f])[:, None]
            seen = ((np.abs(X-C[f, 0:1]) < .5*C[f, 2:3]) & (np.abs(Y-C[f, 1:2]) < .5*C[f, 2:3]*9/16)).mean(1); f = f[(seen < .55) & fast & (m[:, 6] > .1)]
            if len(f) > .4*FPS: warn(f"{g.name} moves outside the picture, {f[0]/FPS:.1f} to {f[-1]/FPS:.1f} s; keep it in view{s.ADVICE}, or move it at another time")
    # --- what the engine and the sound read
    def _save(s, path, A, C, deep):
        """the film as numbers: the pen, the camera, the things that move, what draws itself, the boards"""
        nf = len(C); ft = np.arange(nf)/FPS; f4 = lambda a, o: np.asarray(a).astype(np.float32).tofile(o); i4 = lambda *a: np.array(a, np.int32)
        with open(path+'.bin', 'wb') as o:
            i4(nf, len(A)).tofile(o); f4([FPS, RATE], o); f4(A, o); C.tofile(o); i4(len(s.things)).tofile(o)
            for t in s.things: f4(t.matrix(ft), o)
            R = []
            for t, x, y, c, k, r in s.ticks: q = np.zeros((len(t), 13), np.float32); q[:, 0], q[:, 1], q[:, 2], q[:, 4], q[:, 5], q[:, 6], q[:, 9], q[:, 11] = t, x, y, .85, r, c, 1, k; R.append(q)
            for i, (t, x, y, w, c, k) in enumerate(s.puffs): q = np.zeros((2, 13), np.float32); q[:, 0] = t, t+.001; q[:, 1], q[:, 2], q[:, 4], q[:, 5], q[:, 6], q[:, 9], q[:, 11] = x, y, -k, w, c, 1, 1e6+i; R.append(q)
            R.sort(key=lambda q: q[0, 0]); R = np.concatenate(R) if R else np.zeros((0, 13), np.float32); i4(len(R)).tofile(o); R.tofile(o)
            if s.hall: i4(len(s.slates)).tofile(o); f4([(q.x, q.z, q.i*5 % 4, 0) for q in s.slates], o); [f4(q.height(ft), o) for q in s.slates]; f4(deep, o); i4(*((t.on or s.here).i for t in s.things)).tofile(o)
        for e in s.events:                                          # how fast each thing moves and where, for the sound
            if e['kind'] in ('slide', 'fall'): g = s.things[e['thing']-1]; q = np.arange(0, e['dur']+.02, .02)+e['t']; m = g.matrix(q); P = np.concatenate(g.ink); P = P[::max(1, len(P)//60)]; U = m[:, 0:1]*P[:, 0]+m[:, 1:2]*P[:, 1]+m[:, 4:5]; V = m[:, 2:3]*P[:, 0]+m[:, 3:4]*P[:, 1]+m[:, 5:6]; e['speed'] = [round(float(z), 1) for z in np.hypot(np.gradient(U, axis=0), np.gradient(V, axis=0)).mean(1)/.02]; e['x'] = [round(float(z)+g.on.x, 1) for z in U.mean(1)]
        more = {}
        if s.hall:                                                  # the sound wants to know how wide the hall is; a long film wants chapters
            first = lambda t, b, u: next((q[0] for q in s.text if q[6] is b and t <= q[1] < u and not q[4]), None); ends = [q[0] for q in s.pages[1:]]+[1e9]
            more = dict(reach=s.room.view[0], columns=[x for x, empty in s.room.columns if not empty], chapters=[(round(t, 1), k+1, h.get('name') or first(t, b, u)) for k, ((t, b, h), u) in enumerate(zip(s.pages, ends))])
        return dict(more, moves=[(e['t'], e['t']+e['dur'], s.things[e['thing']-1].name, e['kind'], e['line']) for e in s.events if e['kind'] in ('slide', 'fall', 'blow')], boards=[(e['t0'], e['t1'], e['line']) for e in s.events if e['kind'] == 'board'])
