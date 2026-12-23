"""Why things fall, in twenty seconds: the apple really drops."""
import kit
META = dict(title='Gravity', room='day')

def clip(L):
    L.title('Gravity')                                       # very close, back along the word, a yellow line under it
    x, floor = 62, -34                                       # where the ground is highest
    ground = kit.ground(x, floor, 96)
    L.look(ground); L.sketch(ground)
    apple = L.thing('the apple')                             # a drawing of its own, so that it can move
    picture = kit.apple(x, 26, 26)
    L.look(picture, margin=2.3); apple.sketch(picture)
    arrow = kit.arrow(x, 47, x, 14)
    L.look(ground, apple, arrow, margin=1.15); L.wait(.2)
    apple.fall(floor); L.until(apple)                        # it lands with a thud and a little dust
    L.sketch(arrow, 'yellow')
    L.sentence('Earth pulls', 'it down.')
    L.finish()
