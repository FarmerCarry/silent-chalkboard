"""Things to draw. A shape is a list of strokes, a stroke is a list of (x, y) points in cm on the board.
A picture is a list of (colour, shape) pairs, drawn in that order. Both go to L.sketch(...); in a clip, what is to move goes to thing.sketch(...).
Lines wobble a little, on purpose."""
import math, random
import numpy as np
_r = random.Random(4)
rad = math.radians
FLOATS = False                      # size() gives numpy's numbers; clip.py sets this to True and gets Python's own
def parts(shape):
    """a shape or a picture as (colour or None, strokes) pairs. One stroke or one pair alone is welcome too, and so are shapes and pictures in a list or added up with +"""
    named = lambda q: isinstance(q, (tuple, list)) and len(q) == 2 and (q[0] is None or isinstance(q[0], str)); point = lambda q: len(q) == 2 and not named(q) and not np.iterable(q[0])
    if isinstance(shape, str): raise TypeError(f'{shape!r} is text, not a drawing. A drawing is made without quotes, such as circle(0, 0, 8)')
    if named(shape): return [shape]
    shape = [q for q in (q if hasattr(q, '__len__') else list(q) for q in shape) if len(q)]
    if not shape: return [(None, [])]
    a = shape[0]; n = sum(map(named, shape))
    if n == len(shape): return shape
    if point(a): return [(None, [[tuple(p) for p in shape]])]
    if n == 0 and point(a[0]): return [(None, shape)]
    out = []
    for c, q in (p for s in shape for p in parts(s)):
        if out and out[-1][0] == c: out[-1] = (c, out[-1][1]+list(q))
        else: out.append((c, list(q)))
    return out
def strokes(shape): """only the lines, without colours"""; return [q for _, s in parts(shape) for q in s]
def line(x0, y0, x1, y1, bow=None):
    """a straight line as a hand draws it; bow = how far the middle strays, in cm"""
    d = math.hypot(x1-x0, y1-y0) or 1; b = _r.uniform(-.006, .006)*d if bow is None else bow; nx, ny = -(y1-y0)/d, (x1-x0)/d; n = max(3, int(d/2)); return [[(x0+(x1-x0)*u+nx*b*4*u*(1-u), y0+(y1-y0)*u+ny*b*4*u*(1-u)) for u in np.linspace(0, 1, n)]]
def path(*pts):
    """corners stay corners: path((0,0), (10,0), (10,5))"""
    return [[p for a, b in zip(pts, pts[1:]) for p in line(*a, *b)[0][:-1]]+[tuple(pts[-1])]]
def smooth(pts, closed=False, step=.6):
    """one flowing stroke through these points: hills, wings, brains, anything organic"""
    P = [np.array(p, float) for p in pts]; P = [P[-1]]+P+[P[0], P[1]] if closed else [2*P[0]-P[1]]+P+[2*P[-1]-P[-2]]; out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]):
        n = max(3, int(np.linalg.norm(c-b)/step)); out += [tuple(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)) for t in np.linspace(0, 1, n, endpoint=False)]
    return [out+[tuple(P[-2] if not closed else P[1])]]
def arc(cx, cy, r, a0, a1, ry=None, tilt=0, wob=.008):
    """part of a circle or ellipse, from angle a0 to a1 in degrees (0 = right, 90 = up)"""
    ry = ry or r; n = max(8, int(abs(a1-a0)/360*2*math.pi*max(r, ry)/.8)+4); p = _r.uniform(0, 6); c, s = math.cos(rad(tilt)), math.sin(rad(tilt)); out = []
    for a in np.radians(np.linspace(a0, a1, n)): k = 1+wob*math.sin(2*a+p)+wob*.5*math.sin(3*a+2*p); x, y = r*k*math.cos(a), ry*k*math.sin(a); out.append((cx+x*c-y*s, cy+x*s+y*c))
    return [out]
def circle(cx, cy, r, ry=None, tilt=0, start=80, over=12): return arc(cx, cy, r, start, start+360+over, ry, tilt)
def ring(cx, cy, rx, ry=None, over=34, square=2.9):
    """the loop a teacher throws around the word that matters: a soft rectangle, not closed exactly. rx, ry = half its width and height"""
    ry = ry or rx*.62; n = 110; out = []
    for i in range(n): a = rad(116-(360+over)*i/(n-1)); c, q = math.cos(a), math.sin(a); k = (abs(c)**square+abs(q)**square)**(-1/square)*(1+.012*math.sin(2*a+1)); out.append((cx+rx*k*c+.9*i/n, cy+ry*k*q+.8*i/n))
    return [out]
def box(x, y, w, h): """x, y = lower left corner"""; j = lambda: _r.uniform(-.25, .25); return path((x+j(), y+h+j()), (x+j(), y+j()), (x+w+j(), y+j()), (x+w+j(), y+h+j()), (x+j()-.4, y+h+j()))
def _head(x, y, a, s): return [[(x+s*math.cos(a+rad(d)), y+s*math.sin(a+rad(d))), (x, y)] for d in (152, -152)]
def arrow(x0, y0, x1, y1, bow=0., head=4.): """shaft, then the two sides of the head"""; s = line(x0, y0, x1, y1, bow or None)[0]; k = max(0, len(s)-4); return [s]+_head(x1, y1, math.atan2(y1-s[k][1], x1-s[k][0]), head)
def along(pts, head=4.): """put an arrow head on any stroke"""; p = pts[0] if isinstance(pts[0], list) else pts; k = max(0, len(p)-5); return [p]+_head(*p[-1], math.atan2(p[-1][1]-p[k][1], p[-1][0]-p[k][0]), head)
def wave(x0, x1, y, amp, length, even=False): """a travelling wave that fades in and out; even = full height from end to end"""; x = np.linspace(x0, x1, int(abs(x1-x0)*5)); e = 1. if even else np.clip(np.abs(x-x0)/length*1.2, 0, 1)*np.clip(np.abs(x1-x)/length*1.2, 0, 1); return [list(zip(x, y+amp*e*np.sin((x-x0)/length*2*math.pi)))]
def ripple(x0, y0, x1, y1, amp=2., length=4.8):
    """light or sound on its way from one point to another: a fine wave that swells and dies away. It wants no arrow head; let it move, or let its place tell where it goes"""
    d = math.hypot(x1-x0, y1-y0) or 1; c, s = (x1-x0)/d, (y1-y0)/d; u = np.linspace(0, 1, max(12, int(d*6))); n = max(2, round(2*d/length)); return [[(x0+c*d*q-s*v, y0+s*d*q+c*v) for q, v in zip(u, amp*np.sin(math.pi*u)**.85*np.sin(math.pi*n*u))]]
def ripples(x, y, r0, r1, n=8, start=0, sweep=360, amp=2., length=4.8):
    """n of them around a point, evenly spread, from r0 to r1 cm away: light that is scattered, a sound, a warm stove. start, sweep in degrees: ripples(x, y, 12, 30, 7, 10, 160) is a fan above it"""
    return [ripple(x+r0*c, y+r0*s, x+r1*c, y+r1*s, amp, length)[0] for c, s in ((math.cos(a), math.sin(a)) for a in (rad(start+sweep*k/(n if sweep >= 360 else max(1, n-1))) for k in range(n)))]
def dashes(stroke, on=3., off=2.):
    """cut a stroke into dashes"""
    p = np.array(stroke[0] if isinstance(stroke[0], list) else stroke, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; out = []; a = 0
    while a < L[-1]: q = np.linspace(a, min(L[-1], a+on), 6); out.append(list(zip(np.interp(q, L, p[:, 0]), np.interp(q, L, p[:, 1])))); a += on+off
    return out
def dots(*pts): """taps"""; return [[(x, y), (x+.1, y-.12)] for x, y in pts]
def within(shape):
    """a test for hatch: does a point lie inside this closed outline?"""
    p = strokes(shape)[0]; q = list(zip(p, list(p[1:])+[p[0]])); return lambda x, y: sum((a[1] > y) != (b[1] > y) and x < a[0]+(y-a[1])/(b[1]-a[1])*(b[0]-a[0]) for a, b in q) % 2 == 1
def shade(shape, gap=2.4, slant=.6): """quick shading inside any closed outline:  c = cloud(0, 0, 40); L.sketch(c); L.sketch(shade(c, gap=3.4))"""; shape = strokes(shape); x0, y0, x1, y1 = size(shape[:1]); return hatch(x0, y0, x1-x0, y1-y0, gap, slant, within(shape))
def hatch(x, y, w, h, gap=2.4, slant=.6, inside=None):
    """quick shading in a box; inside = a closed shape, or a function (x, y) -> bool, to shade something else or to leave a hole for a word"""
    if inside is not None and not callable(inside): inside = within(inside)
    out = []; k = -h*slant
    while k < w:
        parts = [[]]; back = len(out) % 2 == 0
        for q in np.linspace(0, 1, max(8, int(h))):
            p = (x+k+q*slant*h, y+q*h)
            if x <= p[0] <= x+w and (inside is None or inside(*p)): parts[-1].append(p)
            elif parts[-1]: parts.append([])                                        # the chalk lifts over the hole
        parts = [q for q in parts if len(q) > 2]; out += [q[::-1] for q in parts[::-1]] if back else parts
        k += gap*_r.uniform(.8, 1.2)
    return out
def disc(x, y, r, pen=.95):
    """a filled disc in one swirl from the rim to the middle; pen = the r it is sketched with:  L.sketch(disc(0, 0, 5), 'blue', r=.95, speed=230)"""
    R = max(r-pen, .05); n = max(R-.1, 0)/(1.9*pen); a = np.linspace(0, 2*math.pi*(1+n), int(36*(1+n))+4); q = R-(R-min(R, .1))*np.clip((a/2/math.pi-1)/max(n, 1e-6), 0, 1); return [[(x+k*math.cos(t), y+k*math.sin(t)) for k, t in zip(q, a)]]
def underline(x0, x1, y, twice=False): a = [[(x0+(x1-x0)*u, y+.5*math.sin(u*5)) for u in np.linspace(0, 1, 24)]]; return a+([[(x1-1-(x1-x0-6)*u, y-2.2+.4*math.sin(u*4+1)) for u in np.linspace(0, 1, 24)]] if twice else [])
def tick(x, y, s=6): return [[(x, y+s*.4), (x+s*.35, y), (x+s, y+s*1.1)]]
def cross(x, y, s=5): return [[(x-s/2, y+s/2), (x+s/2, y-s/2)], [(x+s/2, y+s/2), (x-s/2, y-s/2)]]
def brace(x, y0, y1, w=3.5): """a curly brace from y0 down to y1; w < 0 points left"""; m = (y0+y1)/2; k = 1 if y0 > y1 else -1; return smooth([(x, y0), (x+w*.45, y0-1.2*k), (x+w*.5, (y0+m)/2), (x+w*.55, m+1.3*k), (x+w, m), (x+w*.55, m-1.3*k), (x+w*.5, (y1+m)/2), (x+w*.45, y1+1.2*k), (x, y1)])
class axes:
    """a graph: g = axes(x, y, w, h, (xmin, xmax), (ymin, ymax)); L.sketch(g.frame()); L.sketch(g.plot(lambda x: x*x), color='yellow'); g.at(2, 4) -> a point on the board"""
    def __init__(s, x, y, w, h, xr=(0, 1), yr=(0, 1)): s.x, s.y, s.w, s.h, s.xr, s.yr = x, y, w, h, xr, yr
    def at(s, a, b): return (s.x+(a-s.xr[0])/(s.xr[1]-s.xr[0])*s.w, s.y+(b-s.yr[0])/(s.yr[1]-s.yr[0])*s.h)
    def frame(s, over=5): return arrow(s.x, s.y-1.5, s.x, s.y+s.h+over)+arrow(s.x-1.5, s.y, s.x+s.w+over, s.y)
    def plot(s, f, a=None, b=None, n=90): a = s.xr[0] if a is None else a; b = s.xr[1] if b is None else b; p = [s.at(u, f(u)) for u in np.linspace(a, b, n)]; return [[q for q in p if s.y-.5 <= q[1] <= s.y+s.h+3]]
    def bar(s, a, b, width): x, y = s.at(a, b); return path((x-width/2, s.y+.3), (x-width/2, y), (x+width/2, y), (x+width/2, s.y+.3))
    def marks(s, xs=(), ys=(), size=1.6): return [[(s.at(a, s.yr[0])[0], s.y-size/2), (s.at(a, s.yr[0])[0], s.y+size/2)] for a in xs]+[[(s.x-size/2, s.at(s.xr[0], b)[1]), (s.x+size/2, s.at(s.xr[0], b)[1])] for b in ys]
# --- small things people recognise at once; (x, y) = centre, s = height in cm (cloud, moon, star, heart: width; sun: the disc is .64 s wide, the rays reach .62 s from the centre)
def sun(x, y, s=20, rays=8): r = s*.32; return circle(x, y, r)+[[(x+(r+s*.12)*math.cos(a), y+(r+s*.12)*math.sin(a)), (x+(r+s*(.30 if k % 2 == 0 else .22))*math.cos(a), y+(r+s*(.30 if k % 2 == 0 else .22))*math.sin(a))] for k in range(rays) for a in [rad(80-360/rays*k)]]
def moon(x, y, s=16): return [arc(x, y, s*.5, 60, 300)[0]+arc(x+s*.27, y, s*.44, 262, 98)[0]+[arc(x, y, s*.5, 60, 61)[0][0]]]
def cloud(x, y, w=30): h = w*.42; return smooth([(x-w*.48, y-h*.35), (x-w*.5, y+h*.05), (x-w*.30, y+h*.22), (x-w*.20, y+h*.62), (x+w*.06, y+h*.62), (x+w*.16, y+h*.30), (x+w*.38, y+h*.32), (x+w*.5, y-h*.05), (x+w*.44, y-h*.36), (x, y-h*.40), (x-w*.48, y-h*.35)])
def person(x, y, s=24): k = s/24; q = lambda a, b: (x+a*k, y+b*k); return circle(x, y+9*k, 3*k)+[[q(0, 6), q(.2, -2)], [q(-5, 1), q(0, 4), q(5, 1.4)], [q(-4, -12), q(.2, -2), q(4.2, -12)]]
def star(x, y, s=8): return path(*[(x+s*.5*math.cos(rad(90+144*k)), y+s*.5*math.sin(rad(90+144*k))) for k in range(6)])
def bolt(x, y, s=30): k = s/39; q = [(x+a*k, y+b*k) for a, b in ((-4.5, 19.5), (7.5, 19.5), (1.5, 4.5), (10.5, 4.5), (-8.5, -19.5), (-1.5, -.5), (-10.5, -.5))]; return path(*q, q[0])
def heart(x, y, s=12): t = np.linspace(0, 2*math.pi, 60); return [[(x+s*.031*16*math.sin(a)**3, y+s*.031*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))) for a in t]]
def bulb(x, y, s=20): k = s/20; return smooth([(x-2.6*k, y-4.5*k), (x-3.2*k, y-1.5*k), (x-6*k, y+2*k), (x-5.2*k, y+7*k), (x, y+9.6*k), (x+5.2*k, y+7*k), (x+6*k, y+2*k), (x+3.2*k, y-1.5*k), (x+2.6*k, y-4.5*k)])+[[(x-2.8*k, y-6*k), (x+2.8*k, y-5.7*k)], [(x-2.4*k, y-7.8*k), (x+2.4*k, y-7.5*k)], [(x-1.6*k, y-3*k), (x-1*k, y+2.6*k), (x, y+1*k), (x+1*k, y+2.6*k), (x+1.6*k, y-3*k)]]
def move(shape, dx=0, dy=0, scale=1., turn=0., about=(0, 0), flip=False):
    """a copy of a shape or picture, moved, scaled and turned (degrees) about a point; flip = mirrored left to right"""
    c, n, f = math.cos(rad(turn)), math.sin(rad(turn)), -1 if flip else 1; go = lambda s: [[(about[0]+dx+scale*((x-about[0])*f*c-(y-about[1])*n), about[1]+dy+scale*((x-about[0])*f*n+(y-about[1])*c)) for x, y in q] for q in s]; P = parts(shape); return go(P[0][1]) if len(P) == 1 and P[0][0] is None else [(k, go(q)) for k, q in P]
def behind(shape, *fronts):
    """what is left of a shape that stands behind others: its lines stop at their outlines (each front is a closed line). Chalk covers nothing, so what is hidden must not be drawn"""
    hidden = [within(f) for f in fronts]
    def cut(S):
        out = []
        for p in S:
            run = []
            for a, b in zip(p, list(p[1:])+[p[-1]]):
                n = max(1, int(math.dist(a, b)/.35))
                for k in range(n):
                    q = (a[0]+(b[0]-a[0])*k/n, a[1]+(b[1]-a[1])*k/n)
                    if any(h(*q) for h in hidden): run = out.append(run) or [] if len(run) > 3 else []
                    else: run.append(q)
            len(run) > 3 and out.append(run)
        return out
    P = parts(shape); return cut(P[0][1]) if len(P) == 1 and P[0][0] is None else [(k, c) for k, q in P if (c := cut(q))]
def size(shape): """left, low, right, high edge"""; p = np.array([q for s in strokes(shape) for q in s]); e = (*p.min(0), *p.max(0)); return tuple(float(v) for v in e) if FLOATS else e

# --- pictures in several colours; (x, y) = the middle, s = the height in cm unless it says otherwise
def _at(x, y, k, *lines): return [smooth([(x+a*k, y+b*k) for a, b in q])[0] for q in lines]
def _pts(x, y, k, q): return [(x+a*k, y+b*k) for a, b in q]
def earth(x, y, r=20):
    """the globe: a blue circle, green land. r = its radius"""
    k = r/10; A = [(-7.6, 5.6), (-5.2, 6.4), (-2.6, 7.2), (-1.4, 5.6), (-3.2, 4.0), (-3.8, 2.4), (-5.2, 1.6), (-4.2, .4), (-3.0, -.2), (-1.4, -1.6), (-2.2, -4.0), (-3.4, -6.4), (-4.4, -4.4), (-5.0, -1.8), (-6.4, .8), (-8.0, 2.8)]; B = [(2.0, 5.4), (3.8, 7.0), (6.2, 6.2), (7.6, 4.2), (6.4, 3.0), (7.8, .6), (6.6, -1.6), (5.4, -4.6), (4.0, -3.0), (3.4, -.4), (1.6, .8), (1.4, 2.8), (2.8, 3.8)]
    return [('blue', circle(x, y, r)), ('green', [smooth(_pts(x, y, k, q), closed=True)[0] for q in (A, B)])]
def ground(x, y, w=96, bulge=14):
    """the edge of the Earth to stand on: a flat arch w cm wide whose top is at (x, y), with a hint of land"""
    R = (w*w/4+bulge*bulge)/(2*bulge); h = math.degrees(math.asin(w/2/R)); k = w/96; return [('blue', arc(x, y-R, R, 90+h, 90-h, wob=.0006)), ('green', _at(x, y, k, [(-34, -7.4), (-27, -8.4), (-20, -9), (-21, -13), (-26, -16)], [(8, -1), (15, -4.6), (9, -8), (13, -12), (8, -16)], [(31, -6), (27, -10), (32, -13), (29, -17)]))]
def apple(x, y, s=24):
    k = s/24; body = smooth(_pts(x, y, k, [(0, 6.2), (-4.4, 8.2), (-9.6, 6.6), (-12, .8), (-10.6, -6), (-6.2, -11.4), (-2.6, -11.8), (0, -10.8), (2.6, -11.8), (6.2, -11.4), (10.6, -6), (12, .8), (9.6, 6.6), (4.4, 8.2), (0, 6.2)])); return [('red', body), ('white', _at(x, y, k, [(.2, 5.6), (.6, 9), (-.8, 12.4)], [(-7.8, 3.4), (-8.8, .4), (-8.4, -2.4)])), ('green', _at(x, y, k, [(.8, 9), (3.4, 13), (9, 13.4), (6.2, 9.4), (.8, 9)]))]
def crater_moon(x, y, r=9): """the full Moon with craters; r = its radius. In a clip, fill it first or afterwards with L.fill(circle(x, y, r), 'white')"""; return circle(x, y, r)+[q for a, b, c in ((-.34, .36, .22), (.38, -.18, .17), (-.10, -.50, .12), (.30, .48, .10)) for q in circle(x+a*r, y+b*r, c*r)]
def drop(x, y, s=16): k = s/16; return smooth(_pts(x, y, k, [(0, 8), (-2.4, 3.2), (-5.2, -2), (-4.4, -6.4), (0, -8), (4.4, -6.4), (5.2, -2), (2.4, 3.2), (0, 8)]))
def leaf(x, y, s=24, turn=0): """a leaf with its veins; s = its length"""; k = s/24; o = smooth(_pts(0, 0, k, [(-12, 0), (-5, 5.8), (4, 5.4), (12, 0), (4, -5.4), (-5, -5.8), (-12, 0)])); return move([('green', o+[_pts(0, 0, k, [(-16, -1), (-12, 0), (9, 0)])]+[_pts(0, 0, k, [(a, 0), (a+3.6, b)]) for a in (-6, -1, 4) for b in (3.4, -3.4)])], x, y, turn=turn)
def flame(x, y, s=22): k = s/22; return [('orange', smooth(_pts(x, y, k, [(0, 11), (-1.6, 5.6), (-6.2, .4), (-6.4, -6), (-2.6, -10.6), (2.6, -10.6), (6.4, -6), (5, -.4), (3.2, 3), (2, 6.4), (0, 11)]))), ('yellow', smooth(_pts(x, y, k, [(0, 1.6), (-2.8, -3), (-2.4, -7.6), (0, -9.4), (2.4, -7.6), (2.6, -3.4), (0, 1.6)])))]
def tree(x, y, s=44): k = s/44; return [('orange', [_pts(x, y, k, [(-2.6, -4), (-2.8, -14), (-4.8, -22)]), _pts(x, y, k, [(2.6, -4), (2.8, -14), (4.8, -22)])]), ('green', smooth(_pts(x, y, k, [(-3, -4), (-11, -5), (-14, 1), (-12, 6), (-13, 12), (-7, 15), (-4, 21), (4, 21), (8, 15), (13.4, 12), (12, 5), (14, 0), (10, -5), (3, -4), (-3, -4)])))]
def house(x, y, s=30): k = s/30; return [('white', path(*_pts(x, y, k, [(-12, 1), (-12, -15), (12, -15), (12, 1)]))+path(*_pts(x, y, k, [(-3, -15), (-3, -6), (3, -6), (3, -15)]))), ('red', path(*_pts(x, y, k, [(-16, 0), (0, 15), (16, 0), (-16, 0)])))]
def rocket(x, y, s=40): k = s/40; return [('white', smooth(_pts(x, y, k, [(0, 20), (-5, 12), (-6, 0), (-5, -10), (5, -10), (6, 0), (5, 12), (0, 20)]))), ('blue', circle(x, y+5*k, 2.7*k)), ('red', path(*_pts(x, y, k, [(-5.8, -2), (-10.5, -9), (-10, -14), (-5, -10)]))+path(*_pts(x, y, k, [(5.8, -2), (10.5, -9), (10, -14), (5, -10)]))), ('orange', _at(x, y, k, [(-3, -11), (-2.2, -16), (0, -20), (2.2, -16), (3, -11)]))]
def eye(x, y, s=18): k = s/18; return [('white', smooth(_pts(x, y, k, [(-17, 0), (-9, 6.6), (0, 8.8), (9, 6.6), (17, 0)]))+smooth(_pts(x, y, k, [(-17, 0), (-9, -5.6), (0, -7.4), (9, -5.6), (17, 0)]))), ('blue', circle(x, y+.4*k, 6*k)), ('white', disc(x, y+.4*k, 2.6*k, .56))]
def magnet(x, y, s=30): """a horseshoe magnet, open at the bottom"""; k = s/30; u = lambda R: [(x+R*k*math.cos(a), y+(3+R*math.sin(a))*k) for a in np.linspace(math.pi, 0, 30)]; e = -15; return [('red', [[(x-12*k, y+(e+6)*k)]+u(12)+[(x+12*k, y+(e+6)*k)], [(x-5.4*k, y+(e+6)*k)]+u(5.4)+[(x+5.4*k, y+(e+6)*k)]]), ('white', path(*_pts(x, y, k, [(-12, e+6), (-12, e), (-5.4, e), (-5.4, e+6), (-12, e+6)]))+path(*_pts(x, y, k, [(12, e+6), (12, e), (5.4, e), (5.4, e+6), (12, e+6)])))]
def atom(x, y, s=44): """a nucleus and three orbits. In a clip, an electron on its own: disc(...) in a thing that moves along(arc(...))"""; r = s/2; return [('red', disc(x, y, .11*r, .56)), ('blue', [arc(x, y, r, 0, 368, ry=r*.34, tilt=t, wob=0)[0] for t in (0, 60, 120)])]
def gear(x, y, r=14, teeth=10): """r = its radius, teeth included"""; q = []; [q.extend([(x+R*math.cos(a), y+R*math.sin(a))]) for i in range(teeth) for R, a in ((r*.78, 2*math.pi*(i-.30)/teeth), (r, 2*math.pi*(i-.17)/teeth), (r, 2*math.pi*(i+.17)/teeth), (r*.78, 2*math.pi*(i+.30)/teeth))]; return path(*q, q[0])+circle(x, y, r*.26)
def fish(x, y, s=30): """s = its length, swimming to the left"""; k = s/30; return smooth(_pts(x, y, k, [(13, 6.5), (6, .8), (-4, 6), (-12, 3), (-15, 0), (-12, -3), (-4, -6), (6, -.8), (13, -6.5), (10.6, 0), (13, 6.5)]))+dots((x-9.4*k, y+1.4*k))+_at(x, y, k, [(-5.4, 3.6), (-4, 0), (-5.4, -3.6)])
def snowflake(x, y, s=22): r = s/2; return [[(x+r*math.cos(a), y+r*math.sin(a)), (x-r*math.cos(a), y-r*math.sin(a))] for a in (rad(90), rad(30), rad(-30))]+[[(x+r*.55*math.cos(a)+r*.30*math.cos(a+d), y+r*.55*math.sin(a)+r*.30*math.sin(a+d)), (x+r*.55*math.cos(a), y+r*.55*math.sin(a)), (x+r*.55*math.cos(a)+r*.30*math.cos(a-d), y+r*.55*math.sin(a)+r*.30*math.sin(a-d))] for i in range(6) for a in [rad(30+60*i)] for d in [rad(55)]]
def cup(x, y, s=22): k = s/22; return path(*_pts(x, y, k, [(-9, 8), (-7.4, -10), (7.4, -10), (9, 8)]))+circle(x, y+8*k, 9*k, ry=2.2*k)+_at(x, y, k, [(8.6, 4), (14, 4.6), (14.4, -2.4), (7.9, -4.4)])
def thermometer(x, y, s=44, level=.6): """level = how high the red stands, 0 to 1"""; k = s/44; return [('white', [[(x-2.4*k, y-13*k), (x-2.4*k, y+19*k)]+[(x+2.4*k*math.cos(a), y+(19+2.4*math.sin(a))*k) for a in np.linspace(math.pi, 0, 10)]+[(x+2.4*k, y-13*k)]]+arc(x, y-17*k, 4.8*k, 121, 419)), ('red', disc(x, y-17*k, 3.*k, .56)+[[(x, y-13*k), (x, y+(-13+31*level)*k)]])]
def mountain(x, y, w=60): k = w/60; return [('white', path(*_pts(x, y, k, [(-30, -14), (-12, 10), (-5, 2), (8, 18), (30, -14)]))+_at(x, y, k, [(2.6, 11.4), (5, 8.6), (7.4, 11.4), (9.6, 8.4), (13, 11)]))]
def boat(x, y, s=34): k = s/34; return [('orange', path(*_pts(x, y, k, [(-17, -7), (-11, -15), (11, -15), (17, -7), (-17, -7)]))), ('white', path(*_pts(x, y, k, [(0, -7), (0, 17), (12, -3), (0, -3)]))+path(*_pts(x, y, k, [(-1.8, 12), (-10, -3), (-1.8, -3), (-1.8, 12)])))]
def car(x, y, s=44): """s = its length"""; k = s/44; return [('red', smooth(_pts(x, y, k, [(-22, -5), (-21.6, 1), (-13, 3), (-7, 10), (6, 10), (12, 3), (20.6, 1.4), (22, -5)]))+[_pts(x, y, k, [(-22, -5), (-17.4, -5)]), _pts(x, y, k, [(-8.6, -5), (8.6, -5)]), _pts(x, y, k, [(17.4, -5), (22, -5)])]), ('white', circle(x-13*k, y-6*k, 4*k)+circle(x+13*k, y-6*k, 4*k)+path(*_pts(x, y, k, [(-9.6, 3.6), (-5.4, 8), (4.6, 8), (8.6, 3.6), (-9.6, 3.6)])))]
def clock(x, y, r=14, hour=10, minute=10): """a clock face. In a clip, draw the hands in a thing of their own to let them turn: spin(-360)"""; h = lambda a, l: [(x, y), (x+l*r*math.sin(rad(a)), y+l*r*math.cos(rad(a)))]; return circle(x, y, r)+[[(x+.84*r*math.sin(rad(a)), y+.84*r*math.cos(rad(a))), (x+.94*r*math.sin(rad(a)), y+.94*r*math.cos(rad(a)))] for a in range(0, 360, 90)]+[h(30*hour+minute/2, .5), h(6*minute, .76)]
def brain(x, y, s=26): k = s/26; return [('pink', smooth(_pts(x, y, k, [(2, -8), (-6, -8.6), (-11, -5), (-15.6, -1), (-14.6, 5), (-10, 8.4), (-5, 12), (2, 12.4), (9, 10.4), (13.6, 6), (15.6, 0), (13, -5), (8, -6), (6, -12), (3, -12.6), (2, -8)]))+_at(x, y, k, [(-14, 1), (-9.6, 2.4), (-8, -1.6), (-4, -2)], [(-9, 7), (-5, 5), (-4.4, 9)], [(0, 11.6), (.4, 7), (4.6, 6.4), (4.4, 2), (0, 1)], [(13, 3), (9, 3.4), (8.6, -1), (4, -2.6)], [(-4, -8), (-1, -5), (3.6, -6)]))]
def balloon(x, y, s=34): """s = its height; the knot is at the bottom"""; k = s/34; return smooth(_pts(x, y, k, [(0, -15), (-5.4, -11), (-12, -5), (-14.4, 4), (-10.4, 13), (0, 17), (10.4, 13), (14.4, 4), (12, -5), (5.4, -11), (0, -15)]))+path(*_pts(x, y, k, [(0, -14.6), (-2, -17), (2, -17), (0, -14.6)]))
def coin(x, y, r=9): k = r/9; return [('yellow', circle(x, y, r)+circle(x, y, r*.76, start=200)+path(*_pts(x, y, k, [(-1.9, 2.2), (.4, 4.2), (.4, -4.2)])))]
def basket(x, y, w=36): """a shopping basket with its handle; (x, y) = the middle of its rim. Put things into it with behind(...)"""; k = w/36; return path(*_pts(x, y, k, [(-18, 0), (-14, -13), (14, -13), (18, 0), (-18, 0)]))+[_pts(x, y, k, [(-15.8, -6.6), (15.8, -6.6)]), _pts(x, y, k, [(-6, -.6), (-5, -12.6)]), _pts(x, y, k, [(5, -12.6), (6, -.6)])]+arc(x, y, 15*k, 0, 180, ry=14*k)
def molecule(x, y, r=7): """water: one oxygen, two hydrogens"""; return [('red', circle(x, y+r*.5, r)), ('white', circle(x-1.36*r, y-.62*r, r*.62)+circle(x+1.36*r, y-.62*r, r*.62))]
def __getattr__(name):
    """a picture that is not here: say what there is"""
    if name.startswith('__'): raise AttributeError(name)
    raise AttributeError(f"there is no picture called {name!r}. There is: {', '.join(sorted(k for k, v in globals().items() if callable(v) and not k.startswith('_') and k not in ('rad', 'parts', 'strokes', 'size')))}. How to draw your own: references/drawing.md")
