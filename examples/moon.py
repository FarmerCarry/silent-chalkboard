"""Why the Moon does not fall down: it moves sideways while the Earth pulls it in, so it goes round. The drawing shows it."""
import kit
META = dict(title='The Moon', room='night')

def clip(L):
    L.title('The Moon')
    x, y, far = 64, -10, 41                                  # the Earth, and how far away the Moon is
    earth, ball = kit.earth(x, y, 14), kit.crater_moon(x, y+far, 7)
    L.look(earth, margin=3); L.sketch(earth)
    moon = L.thing('the Moon')                               # everything that is drawn into this thing travels together
    L.look(ball, (x, y+far-10, x+32, y+far+10), margin=2.2)
    moon.sketch(ball); moon.fill(kit.circle(x, y+far, 6.6))
    moon.sketch(kit.arrow(x+10, y+far, x+31, y+far), 'yellow')
    moon.sketch(kit.arrow(x, y+far-10, x, y+17), 'blue')
    L.sentence(('moves sideways', 'yellow'),
               lambda: moon.orbit(x, y, turns=-.80, T=7.6, trail='white'),       # clockwise, and dashes stay behind
               ('as gravity', 'blue'), ('pulls it in.', 'blue'), 'It orbits!', view='board')
    L.finish()
