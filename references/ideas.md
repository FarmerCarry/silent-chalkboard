# From a topic to twenty seconds

Ask one question: **what would I move with my hands to explain this to a child?** That movement is the clip. The sentence only names the cause.

1. Write down the one surprising fact.
2. Find the thing that moves because of it. If nothing moves, let something appear, shrink, or be taken away.
3. Cut the sentence until it fits on a sticky note. No "is caused by", no technical word that the drawing does not show.
4. Look at the "careful" column of the table: popular topics come with popular mistakes.

## 22 topics, already cut down

| Title | What moves | Sentence (each / is a new line) | Room | Careful |
|---|---|---|---|---|
| Gravity | an apple falls onto the round Earth | Earth pulls / it down. | day | |
| The Moon | the Moon with two arrows goes round the Earth | moves sideways / as gravity / pulls it in. / It orbits! | night | it falls all the time and always misses |
| Night | the globe turns beside the Sun; a red dot (you) goes from light to dark | The Sun stays. / You turn away. | night | |
| Seasons | a leaning globe goes round the Sun, always leaning the same way | Earth leans. / Your half tips / to the Sun, / then away. | night | not the distance: the Earth is closest in January |
| Tides | the Moon goes round, the stretched sea turns with it | The Moon / stretches / the sea. | night | two bulges, one on each side |
| Why ice floats | an ice cube rises through a glass | Frozen water / takes more room, / so it floats. | day | |
| Why thunder is late | an arrow of light jumps, red arcs of sound crawl | Light is there / at once. / Sound needs / 3 seconds a km. | night | |
| Echo | arcs slide to a mountain and come back | Sound goes there / and back. | day | |
| Autumn | the green tone of a leaf fades, the yellow stays | The green goes. / The yellow was / always there. | day | true for yellow and orange; red is made new |
| Rainbows | a white line enters a drop, coloured lines leave it | Each colour / bends its own way. | day | red is on the outside |
| Rockets | flames go down, the rocket goes up | Gas goes down, / the rocket / goes up. | night | it does not push against the air |
| Why boats float | a boat sinks a little into the water and stops | It pushes water / away. The water / pushes back. | day | |
| Magnets | a nail jumps to the magnet | Near a magnet, / iron becomes / a magnet too. | day | not all metals: iron, nickel, cobalt |
| Levers | a beam tips although one side is lighter | Twice as far, / half the force. | day | |
| Pendulum | two weights swing at the same beat, one is heavier | Only the length / sets the beat. | day | for small swings |
| Fire | a glass slides over the flame, the flame shrinks and is gone | No air, / no fire. | day | |
| Your heart | the heart beats | 100,000 times / a day. | day | "about" for a resting adult |
| Leaves eat light | sun rays reach the leaf, a bubble leaves it | Light turns / air and water / into sugar. | day | |
| Black holes | a star runs in along a spiral and is gone | Too close, / and not even / light gets out. | night | from far away it pulls like any star of the same mass |
| Interest | a point climbs a curve that bends upwards | Interest earns / interest, too. | day | say the rate if you show a number |
| Inflation | a balloon called "price" lifts the full basket, the coin stays on the ground | Prices rise. / Your coin / buys less. | day | one dear thing is not inflation: prices in general rise |
| Noise cancelling | a second wave, upside down, slides onto the first; both vanish | They play / the noise / upside down. | day | works best for a steady hum |

## Three movements in code

A leaning globe that goes round and keeps leaning the same way, while the hand writes:

```python
def clip(L):
    L.title('Seasons')
    x, y, far = 63, -4, 36
    L.look((x-46, y-46, x+46, y+46)); L.sketch(kit.sun(x, y, 22), 'yellow')
    globe = L.thing('the Earth')
    globe.sketch(kit.circle(x+far, y, 7.5), 'blue')                                # first the body: it turns around its middle
    globe.sketch(kit.line(x+far-5.4, y+12.6, x+far+5.4, y-12.6), 'white')          # the axis
    globe.fill(kit.arc(x+far, y, 7, 25, 205), 'green')
    L.sentence('Earth *leans*.', lambda: globe.orbit(x, y, turns=1, T=8, face=False, trail='blue'),
               'Your half tips', 'to the Sun,', 'then away.', view='board')
    L.finish()
```

A graph that a point draws by itself:

```python
    g = kit.axes(26, -40, 76, 78, (0, 30), (0, 8)); f = lambda years: 1.07**years
    L.look(g.frame()); L.sketch(g.frame())
    money = L.thing('the money'); money.sketch(kit.disc(*g.at(0, 1), 2.2), 'yellow', r=.8)
    money.along(g.plot(f), T=6, trail='yellow')
    L.sentence('Interest earns', '*interest*, too.', view='board'); L.until(money)
```

Something rises, overshoots a little and settles:

```python
    ice = L.thing('the ice'); ice.sketch(kit.box(54, -40, 20, 20))
    ice.slide(0, 36, T=2.6); L.until(ice)
    ice.slide(0, -3, T=.5); ice.slide(0, 2, T=.6, at=ice.done)
```

## Longer than one clip

For a series, make one clip per idea and give all of them the same room. For a single longer film take the hall: up to four parts, each on a board of its own with its heading, its movement and its few words, and all four in the last picture (`boards.md`). In the other two rooms, end a part with `L.wait(1)`, then `L.wipe()`, then a new `L.title(...)`; two parts are enough there. More than four parts is a lecture, and a lecture needs a voice.
