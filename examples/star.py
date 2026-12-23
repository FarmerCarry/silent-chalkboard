"""The life of a star on the four boards of the lecture hall, one stage on each: birth, long life, giant, the end.

A colour means the same on every board: violet = gas, yellow = a star like the Sun (and its fuel), red = a cool, swollen star, white = the hottest stars, green = the Earth.
Distances and speeds of the planets are true to scale, and the giant against them; the small Sun and the planets are drawn much too large."""
import math, kit
META = dict(title='The life of a star', room='hall')
X, Y, AU = 62, -2, 40                                                # where the Sun stands on boards 2 and 3; the way from the Sun to the Earth, in cm
PLANETS = (('Earth', 1., 2.6, 1., -48, 'green'), ('Venus', .723, 2.3, 1.63, 215, 'white'), ('Mercury', .387, 1.2, 4.15, 150, 'white'))     # distance, size, rounds in one year, where it starts, colour
FAST = 2.3                                                           # how fast the hand writes

# ---- shapes
def at(x, y, r, a): """the point r away from (x, y) in the direction a"""; return x+r*math.cos(math.radians(a)), y+r*math.sin(math.radians(a))
def gas(x, y, w, h):
    """the outline of a cloud, w wide and h high"""
    out, a = [], 12
    for b in (34, 40, 30, 38, 33, 42, 31, 37, 35, 40):               # every bump covers so many degrees
        for i in range(24): u = i/24; k = .86+.16*math.sin(math.pi*u)**.62+.03*math.sin(math.radians(2*(a+b*u)+40)); c = math.radians(a+b*u); out.append((x+w/2*k*math.cos(c), y+h/2*k*math.sin(c)))
        a += b
    return [out+out[:2]]
def inwards(x, y, r, a, end=9): """the way of falling gas: nearer and round"""; return [[(x+q*math.cos(c), y+.76*q*math.sin(c)) for i in range(31) for q, c in [(r+(end-r)*i/30, math.radians(a+85*i/30))]]]
def rays(x, y, r, s): return [[at(x, y, r, 360*(i+.1)/7), at(x, y, s, 360*(i+.1)/7)] for i in range(7)]
def burst(x, y, r):
    """an explosion: one line that jumps out and in"""
    q = [p for i, k in enumerate((1, .72, .9, .66, 1, .78, .94, .68, .98, .74, .92, .7)) for p in (at(x, y, r*k, 90+30*i), at(x, y, r*.42, 105+30*i))]; return kit.path(*q, q[0])

# ---- parts that come more than once
def ball(L, name, x, y, r, color): """a star, filled with the side of the chalk"""; g = L.thing(name); g.sketch(kit.disc(x, y, r-.45, 1.25), color, r=1.7, quick=2); return g
def heading(L, text, y=30, color=None): L.write(text, -106, y, 12, color, quick=2.5)
def sentence(L, *lines, y=6, size=7.5): L.sentence(*lines, view=None, size=size, y=y, quick=FAST)
def drift(L, T): """the whole board, and from there slowly closer while the hand writes"""; L.shot(1, 0, 256, .8); L.shot(-1, 0, 243, T)
def tank(L): L.sketch(kit.box(-105, -44, 108, 15), 'white', quick=1.8)
def planets(L, word=None):
    """the Sun and its three nearest planets; the Earth gets its name, or a question mark that travels with it"""
    sun = ball(L, 'the Sun', X, Y, 6.5, 'yellow'); out = []; word and sun.sketch(rays(X, Y, 8.8, 12), 'yellow', quick=2)
    for name, d, r, n, a, c in PLANETS:
        x, y = at(X, Y, AU*d, a); p = L.thing(name); p.sketch(kit.disc(x, y, r, .7), c, r=.7); out.append(p)
        if name == 'Earth': L.write(word, 78, -55, 6, 'green', quick=FAST) if word else p.write('?', x+4.6, y+.6, 6, 'green')
    return out
def circle(P, t, T, years=1., dashes=()):
    """so many years pass in T seconds: the Earth goes round once in each, Mercury four times"""
    for p, (name, d, r, n, a, c) in zip(P, PLANETS): p.orbit(X, Y, turns=n*years, T=T, at=t, face=False); name in dashes and p.trail('white', t, T/n/years)

def clip(L):
    # ---- 1: gas falls together until it shines
    L.title('The life of a star', width=212, size=12.6, top=56, underline='violet')
    x, y = 62, -17; L.look((x-51, y-39, x+51, y+39), margin=1.13)
    cloud = L.thing('the cloud'); cloud.sketch(gas(x, y, 100, 74), 'violet', quick=1.8); bits = []
    for i, (r, a) in enumerate(((40, 10), (30, 70), (38, 128), (28, 188), (41, 250), (31, 310))): g = L.thing(f'gas {i+1}'); g.sketch(kit.dots(inwards(x, y, r, a)[0][0]), 'violet', r=1.05); bits.append((g, inwards(x, y, r, a)))
    drift(L, 4.9); t = L.t+.4; cloud.scale(.88, T=4, at=t)
    for g, way in bits: g.along(way, T=4, at=t, trail='violet'); g.fade(T=.4, at=t+3.9)
    heading(L, '1 Birth', y=-1); sentence(L, 'Gravity pulls', 'gas together.', y=-24)
    L.look(cloud, margin=1.05, T=.7); star = ball(L, 'the star', x, y, 7.5, 'yellow'); star.sketch(rays(x, y, 10, 14.5), 'yellow', quick=2); L.wait(.3)
    # ---- 2: the Sun shines for a long time; a little more than half of its fuel is left
    L.next(); heading(L, '2 Long life')
    L.look((36, -57, 116, 12), margin=1.10); P = planets(L, 'Earth'); circle(P, L.t+.1, 7.5, dashes=('Earth', 'Venus', 'Mercury'))
    drift(L, 6); sentence(L, 'Fuel for', '10 billion years.')
    tank(L); L.write('now', -37, -39.4, 6, quick=FAST); L.draw([(-99.5, -36.5), (-51, -36.5)], 'yellow', r=5.2, speed=70, press=.9); L.wait(.15)
    # ---- 3: the tank is empty, the star swells, and swallows two planets
    L.next(name='3 Giant'); L.look((36, -57, 116, 12), margin=1.10, T=1.); S = planets(L); circle(S, L.t+.1, 9.6, 428/360, dashes=('Earth',))
    drift(L, 5.6); tank(L); sentence(L, 'Out of fuel,', 'it *swells.|red*')
    giant = ball(L, 'the giant', X, Y, 6.5, 'red'); t = L.t; giant.scale(33/6.5, T=2.6, at=t); S[2].fade(T=.4, at=t+1.2); S[1].fade(T=.4, at=t+1.75); heading(L, '3 Giant')
    L.look(2, 3, margin=1.10, T=1.2); circle(P, L.t+.3, 2.6, .35); L.until(t+5.1)      # back to board 2: this is what it was
    # ---- 4: two stars, two ends. What will be left is drawn first and hidden under the red
    L.next(); a, b = (90, 36), (52, -21); L.look((36, -38, 102, 48), margin=1.18); L.shot(69, 5, 172, 3.6)
    L.sketch(kit.disc(*a, 2.2, .7), 'white', r=.7); flash = L.thing('the flash'); flash.sketch(burst(*b, 8.5), r=.3, quick=1.3)
    small = ball(L, 'the small star', *a, 8, 'red'); heavy = ball(L, 'the heavy star', *b, 13, 'red')
    shell = L.thing('its shell'); shell.sketch(gas(*a, 21, 21), 'violet', r=.35, quick=2); wave = L.thing('the blown-off gas'); wave.sketch(gas(*b, 31, 31), 'violet', r=.35, quick=2)
    drift(L, 7.4); heading(L, '4 The end')
    sentence(L, 'Small:', lambda: (shell.scale(1.95, T=2.6), small.fade(T=1.4)), 'white dwarf.', size=8)
    sentence(L, 'Heavy:', 'supernova.', y=-33, size=8)
    heavy.scale(.8, T=.5); t = L.t+.3; heavy.fade(T=.25, at=t); flash.scale(3.35, T=.55, at=t); wave.scale(2.25, T=.9, at=t)
    flash.scale(1.08, T=1.75, at=t+.55); wave.scale(1.06, T=1.4, at=t+.9); L.until(t+.9)
    L.finish(still=2.5)
