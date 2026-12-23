# Drawing and moving

Contents: [where things go](#where-things-go) · [lines](#lines) · [pictures with colours](#pictures-with-colours) · [plain pictures](#plain-pictures) · [graphs](#graphs) · [draw what is missing](#draw-what-is-missing) · [change a shape](#change-a-shape) · [making things move](#making-things-move) · [camera](#camera) · [finer control](#finer-control)

A **shape** is a list of strokes, a stroke is a list of (x, y) points in cm. A **picture** is a list of (colour, shape) pairs. `L.sketch`, `thing.sketch` and `L.look` take both. `(x, y)` is the middle unless something else is said. Several shapes may go into one list: `L.sketch([band, shell], 'white')`. Every line wobbles a little, on purpose.

## Where things go

```
y  61 +-----------------------------+--------------------------------+
      |  title (letters 18 cm high  |                                |
      |  or less), yellow line      |       the drawing              |
      |                             |       x 14 to 112              |
   0  |  the sentence, two to four  |       y -57 to 57              |
      |  short lines                |                                |
  -61 +-----------------------------+--------------------------------+
     x -116        -106 ... 6      14                               116
```

The middle of the drawing's half is about (63, 0). Labels are at least 5 cm high (`L.write('N', x, y, 6, 'white', mid=True)`), 7 is better: many people watch on a phone. In `L.write`, y is the line on which the letters stand, and x the left edge, or the middle with `mid=True`.

## Lines

| | |
|---|---|
| `line(x0, y0, x1, y1)` | a straight line by hand |
| `path((x, y), (x, y), …)` | corners stay corners; repeat the first point to close it |
| `smooth([(x, y), …], closed=False)` | one flowing stroke through these points: hills, water, organs |
| `arc(x, y, r, from, to, ry=None, tilt=0)` | degrees, 0 = right, 90 = up |
| `circle(x, y, r, ry=None, tilt=0)` | ry makes an ellipse |
| `ring(x, y, rx, ry)` | the loose loop a teacher throws around a word |
| `box(x, y, w, h)` | x, y = lower left corner |
| `arrow(x0, y0, x1, y1, bow=0, head=4)` | bow bends the shaft |
| `along(stroke, head=4)` | puts an arrow head on the end of a smooth stroke, never of a wave |
| `wave(x0, x1, y, amp, length)` | light, sound, water; it fades in and out at its ends, `even=True` keeps the full height |
| `ripple(x0, y0, x1, y1, amp=2, length=4.8)` | light or sound on its way from one point to another: a fine wave that swells and dies away |
| `ripples(x, y, r0, r1, n=8, start=0, sweep=360)` | n of them around a point, evenly spread, from r0 to r1 cm away: `L.sketch(kit.ripples(60, 0, 10, 24), 'blue', r=.42)`. `start=10, sweep=160` makes a fan above it |
| `dashes(stroke, on=3, off=2)` | cuts a line into dashes |
| `dots((x, y), (x, y), …)` | taps. `L.sketch(kit.dots(...), r=.9)` for bigger ones |
| `disc(x, y, r)` | a filled spot: `L.sketch(kit.disc(60, 0, 3), 'red', r=.95)` |
| `hatch(x, y, w, h)`, `shade(outline)` | quick shading in a box, or inside any closed outline |
| `underline(x0, x1, y)`, `tick(x, y)`, `cross(x, y)`, `brace(x, y0, y1)` | marks |

`L.fill(outline, 'yellow')` fills a closed outline with the side of the chalk, grainy and strong; draw the outline after it. `press=.12` makes it a haze: a cloud, a glow, water. Strong tone swallows what is drawn on it: dots on a filled ball are things of their own, `disc(x, y, 2, 1.25)` with `r=1.2`.

## Clean or careless

A drawing looks careless when its parts are thick, crooked or uneven:
- **No arrow head on a wave.** A wave ends in a steep bend, so the head sits crooked. Let the wave move, or let an even spread show the way: `kit.ripples(x, y, 10, 24)`.
- **Even angles, even lengths.** Six rays stand 60° apart, eight 45°. Uneven ones look like a mistake.
- **Fine chalk for small shapes**: `r=.42` for tight bends. Thick chalk fills them up.
- **What moves needs no arrow.** The movement shows where it goes. Straight arrows are for what stands still: a force, a direction, "this one".

## Pictures with colours

`earth(x, y, r)` · `ground(x, y, w=96)` the round edge of the Earth to stand on, its top at (x, y) · `apple(x, y, s)` · `leaf(x, y, s, turn=0)` · `flame(x, y, s)` · `tree(x, y, s)` · `house(x, y, s)` · `rocket(x, y, s)` · `eye(x, y, s)` · `magnet(x, y, s)` · `atom(x, y, s)` · `thermometer(x, y, s, level=.6)` · `mountain(x, y, w)` · `boat(x, y, s)` · `car(x, y, s)` · `brain(x, y, s)` · `molecule(x, y, r)` water · `coin(x, y, r)`

s = height in cm; for leaf, car and fish it is the length. Another colour for everything: `L.sketch(kit.leaf(60, 0, 40), 'orange')`.

## Plain pictures

They come out white, or in the colour you give: `sun(x, y, s)` · `moon(x, y, s)` a crescent · `crater_moon(x, y, r)` the full Moon · `cloud(x, y, w)` · `person(x, y, s)` · `star(x, y, s)` · `bolt(x, y, s)` · `heart(x, y, s)` · `bulb(x, y, s)` · `drop(x, y, s)` · `gear(x, y, r, teeth=10)` · `fish(x, y, s)` · `snowflake(x, y, s)` · `cup(x, y, s)` · `clock(x, y, r, hour=10, minute=10)` · `balloon(x, y, s)` · `basket(x, y, w)` (x, y) is the middle of its rim

## Graphs

```python
g = kit.axes(24, -44, 74, 74, (0, 10), (0, 100))     # corner x, y, width, height, then the two ranges
L.sketch(g.frame()); L.sketch(g.plot(lambda t: 2**(t*.66)), 'yellow')
ball = L.thing('the point'); ball.sketch(kit.disc(*g.at(0, 1), 1.6), 'red', r=.8)
ball.along(g.plot(lambda t: 2**(t*.66)), T=3)        # a point that travels on the curve
```
`g.bar(x, y, width)` is a bar, `g.marks(xs, ys)` are marks on the axes.

## Draw what is missing

Think in as few strokes as a teacher would use, largest shape first, and give it one tell-tale detail. Build it around (0, 0) with a height of about 20, then put it in its place:

```python
def pyramid(x, y, s):
    k = s/20
    P = lambda *q: [(x+a*k, y+b*k) for a, b in q]
    return [('yellow', kit.path(*P((-13, -10), (0, 10), (13, -10), (-13, -10)))),
            ('white', kit.path(*P((0, 10), (5, -10))))]
```
Look at it with `check … --at` before you go on. If you cannot tell what it is at a glance, neither can the viewer: write a one-word label under it, or draw something else.

## Change a shape

`kit.move(shape, dx, dy, scale=1, turn=0, about=(x, y), flip=False)` gives a moved copy. `kit.size(shape)` gives left, low, right, high.

Chalk covers nothing: a line that is behind something must not be drawn. `kit.behind(shape, front)` leaves out what lies behind a closed outline, for example an apple in a basket:

```python
rim = kit.path((56, -37), (60, -50), (88, -50), (92, -37), (56, -37))
L.sketch(kit.basket(74, -37)); L.sketch(kit.behind(kit.apple(68, -33, 17), rim))
```

## Making things move

A thing turns, grows and travels around the middle of **the first shape** that was drawn into it, so draw its main body first (the Moon, then its arrows). Or give it a point of its own: `L.thing('the flower', around=(60, -48))` grows out of the ground at that point, a wing with `around=` its joint flaps there.

- `t.done` is the moment when its last move ends. `L.until(t)` waits for it; `a.slide(20, at=b.done)` starts when b has arrived. `at=` counts from the beginning of the film, so half a second from now is `at=L.t+.5`.
- `ball.passes(60, 0)` is the moment when it comes past that point, for whatever shall happen there: `flash.scale(3, at=ball.passes(60, 0), sudden=True)`. No need to work it out: every move starts and ends softly.
- Two things that move together get the same `at` and the same `T`.
- Before an important movement: `L.wait(.4)` after the last `L.look(...)`, so that the camera has come to rest, and `L.put_down()`, so that the chalk does not hide it.
- Moves add up: `t.slide(30); t.spin(-180, T=1.1)` rolls a wheel to the right.
- `face=False` in `orbit` keeps the thing upright while it goes round (the tilt of the Earth, a person on a big wheel, a label written on it).
- `t.stretch(.2)` squeezes in one direction, to a fifth of the width: a wing or a book closes. `t.stretch(height=1.6)` pulls a spring, `t.stretch(-1)` turns a page over. `t.beat(.3, T=3, period=.5)` does it and comes back, again and again: wings, with `around=` their joint; `t.beat(1.3, 1.15, period=4)` breathes.
- `sudden=True` in `slide`, `to`, `spin`, `scale` and `stretch` is a bang: fast at once, then slower. Without it a move starts and stops softly.
- Whatever grows, its lines grow too. Draw it thin when it will become large: `t.sketch(shape, r=.35)`. Beyond three times its size it looks soft; draw a large one of its own instead.
- `trail=` leaves dashes behind. They stay when the thing has gone.
- A pendulum, or anything on a hinge (a door, a lever, an arm): draw it at one end of its swing, rod and weight in one thing, then `t.swing(x, y, 60, T=6, period=2)` around the point where it hangs. `fades=.8` lets it die down.
- A heart that beats: `t.beat(1.12, 1.12, T=4, period=.9)`.
- Something that appears bit by bit is simply drawn. Something that vanishes: `t.fade()`.
- Chalk covers nothing: what was drawn first shines through a `fill` and through everything drawn with `L.sketch`. The one exception is a **thing** laid on thickly, `star = L.thing('the star'); star.sketch(kit.disc(62, 0, 9, 1.25), 'yellow', r=1.7)`. That makes a surprise: draw a flash, the star over it, then `star.fade()`, and the flash is there.
- To draw more into a thing after it has moved, just go on with `t.sketch(...)`: it lands where you say and travels along from then on.
- While something moves for longer than two seconds, let the hand write: movement and words together keep people watching.

Moves make their own sounds (a soft scrape, a thud, small ticks for dashes). There is nothing to set.

## Camera

`L.look(...)` takes shapes, things, or a plain frame `(left, low, right, high)`, and finds the width by itself; it never goes closer than 70 cm (`least=50` allows it). `margin=1.15` is tight, `1.3` normal, `2` shows the surroundings. A thing that will fall or fly needs its whole way in the picture: look at the thing and at its goal together. `L.shot(x, y, w)` sets a view by hand; the board is 240 wide, a close word about 90. In the hall, numbers are whole boards: `L.look(1, 2)`.

A view changes at once when you ask for it, so ask after the last stroke that should be seen in the old one. Words are always finished before the camera leaves them, and a finished title rests for a moment.

## Finer control

Rarely needed; the defaults are chosen to look right.

- `L.title(..., size=16, underline=None)`: smaller letters, no yellow line. The letters never get larger than `width` allows, whatever `size` says. A title has one colour (`color='blue'`).
- `L.sentence(..., pause=.4, quick=1.3, size=7, y=-10)`: a breath between the lines, the speed (it finds its own, about 1.4 to 1.9), the size of the letters, the height of the first line. `view=None` leaves the camera alone.
- `L.write(..., quick=1.5, colors={0: 'red'})`: faster; single letters in another colour, counted from 0.
- `L.look(..., T=1.2)`: a slower move of the camera.
- `L.finish(still=3)`: a longer rest at the end.
