---
name: silent-chalkboard
description: Turns any topic into a silent chalkboard explainer video (1080p, 60 pictures a second) - a clip of about 20 seconds, or for a big topic a longer film on four boards that slide. An extreme close-up of chalk writing the title, a chalk drawing that really moves, one short sentence, and the sound of chalk, with no voice and no music. Code draws every stroke in a 3D room (a sunny classroom, a night observatory, a lecture hall), so it needs no AI video model, no account and no credits, and the spelling is always right. Use this skill whenever someone asks for a chalkboard or blackboard video, a chalk ASMR clip, a silent or wordless explainer, a lecture without words, or a short clip for social media that explains an idea with chalk, even if they only say something like "chalkboard gravity" or "do black holes in chalk". Not for lessons with a narrator.
license: PolyForm Perimeter 1.0.0, full terms in LICENSE.md
---

# Silent Chalkboard

One topic in, one short film out: chalk writes the title so close that the grains fly, a drawing appears and then moves, one short sentence says why, and at the end the camera steps back until the board hangs in its room. Nobody speaks. You see the chalk at work, never a hand. The chalk is the sound, over a room that is almost silent (by day a clock and a few birds, at night crickets and a small lamp). The film is wide (16:9), for X, YouTube and slides. There is no upright version: if someone asks for Shorts, Reels or TikTok, make the wide clip and tell them so.

**One idea is one clip.** When a topic has three or more steps that each need a drawing (the life of a star, how bread is made, a proof, a history), use the lecture hall: four boards that slide, one step on each, and in the last picture all of them together. `references/boards.md` explains it; everything below holds there too.

## Make a clip

1. **Set up, once per machine** (under a minute, free):
   `python3 <this folder>/scripts/studio.py setup`
   It runs on Linux with an Intel or AMD processor. A Claude Code cloud session has everything it needs; a Linux computer needs `g++`. The code for Windows has only been tried in an imitation of Windows so far: say that to the person before you start there, write `python` instead of `python3`, and let setup fetch a small compiler by itself (77 MB). If setup says that the machine does not fit, or a step fails on Windows, tell the person to open a cloud session at claude.ai/code.
2. **Plan it in four lines** before you write code: the title (one to three words, or a short question), what moves and which cause that shows, the sentence, the room. Make sure that the science is right. If you are not certain, look it up first: a silent film cannot explain a mistake away.
3. **Write the clip file**, one small Python file in the person's own folder, never inside this skill. Start from the example below. `examples/moon.py` is the richer one, `examples/star.py` the long one on four boards.
4. **Check it**: `python3 <this folder>/scripts/studio.py check my_clip.py`
   It prints what happens when, names every problem with its line, and makes a storyboard picture. **Open that picture and look at it.** It is your own check: there is no need to wait for the person's approval unless they asked to see it first. Correct and check again until it says `no problems found` and the storyboard explains the topic without any help. To look closer: `--at 5,12.5` makes large pictures of those seconds, `--at 20-24` nine pictures of that stretch. Look at the most important movement in this way: can it be followed, and does the camera stand still?
5. **Film it**: `python3 <this folder>/scripts/studio.py film my_clip.py`
   Four to five minutes for a clip of 20 to 28 seconds on four processor cores, about twelve minutes for each minute of film in the hall, so run it in the background. If it is interrupted, the same command goes on where it stopped, and after a small change only the changed parts are filmed again. `draft` instead of `film` gives a small version in one to two minutes. `--room night` films it in the other room, `--out folder` puts it somewhere else, `--fps30` takes half the time and looks a little less smooth.
6. **Hand it over**: read the last picture once more, letter by letter, then give the person the MP4 (it lies in `Chalk clips/<title>/`). Say honestly that you checked still pictures and measurements but cannot watch or hear the film.

## The clip file

```python
import kit                                          # shapes and pictures
META = dict(title='Gravity', room='day')            # name of the file; room: 'day' = sunny classroom, 'night' = observatory, 'hall' = lecture hall with four boards

def clip(L):
    L.title('Gravity')                              # extreme close-up, back along the word, a yellow line under it
    x, floor = 62, -34                              # the drawing lives on the right half of the board
    ground = kit.ground(x, floor, 96)
    L.look(ground); L.sketch(ground)                # look = point the camera at what comes next; sketch = draw it
    apple = L.thing('the apple')                    # a drawing of its own, so that it can move
    picture = kit.apple(x, 26, 26)
    L.look(picture, margin=2.3); apple.sketch(picture)
    arrow = kit.arrow(x, 47, x, 14)
    L.look(ground, apple, arrow, margin=1.15); L.wait(.2)
    apple.fall(floor); L.until(apple)               # it drops, lands with a thud and a little dust
    L.sketch(arrow, 'yellow')
    L.sentence('Earth pulls', 'it down.')           # goes under the title and finds its own size
    L.finish()                                      # chalk down, one step back, a moment of rest
```

Everything happens in the order in which it is written. The hand does one thing at a time; things that move go on while the hand works.

## The board

Centimetres, (0, 0) is the middle, y goes up. Chalk may be anywhere in x -116 to 116 and y -61 to 61. Title and sentence take the left half (x -106 to 6). **The drawing gets the right half: x 14 to 112, y -57 to 57.** A good drawing fills most of that, so make its main part 40 to 90 cm wide or high. Nothing may touch the words; `check` measures it.

Colours: white, yellow, red, blue, green, orange, pink, violet. Give one meaning to each colour, and write the word in the colour of the thing (`*gravity|blue*` when the arrow of gravity is blue). White carries, colour points. The hand has to change the chalk for each colour, which takes about half a second, so draw everything of one colour together.

## What you can say to the hand

| | |
|---|---|
| `L.title('One line')`, `L.title('Two', 'lines')` | the opening. `width=212` lets a long title use the whole board, if the drawing goes below it |
| `L.look(a, b, margin=1.3, T=.8)` | camera to these shapes or things; a larger margin shows more around them |
| `L.board()`, `L.whole()`, `L.shot(x, y, w)` | the writing surface; the whole room; a view w cm wide |
| `L.sketch(shape, 'blue')` | draw anything from `kit`. Pictures such as `kit.apple` bring their own colours. `quick=1.4` draws faster, `r=.8` draws thicker |
| `L.fill(kit.circle(60, 0, 9), 'red')` | a closed outline filled with the side of the chalk, grainy and strong. `press=.12` makes it a haze |
| `L.write('5 km', x, y, 7, 'yellow', mid=True)` | a label. x = its left edge, with `mid=True` its middle; y = the line on which the letters stand; 7 = height of a small letter in cm, at least 5. `quick=1.5` writes faster |
| `L.sentence('First line', ('second', 'blue'), 'and *this* word.')` | the sentence in two to four short lines (two or three under a title of two lines), up to about 14 letters each. Stars make a word yellow, or another colour as shown above. Between lines may stand something to do at that moment: `lambda: moon.orbit(64, 0)`; then add `view='board'` so that the drawing stays in the picture |
| `L.wait(.5)`, `L.until(thing)`, `L.put_down()` | rest; wait until a thing has arrived (or until a second, `L.until(12.5)`); lay the chalk down, so that nothing hides a movement |
| `L.wipe()` | the felt duster cleans the whole board, about five seconds. Then go on with a new title. Only for longer clips |
| `L.next()`, `L.next(beside=True)`, `L.back(1)`, `L.look(1, 2)` | in the hall: slide to a fresh board; the one beside it; back to board 1; look at two boards. `references/boards.md` |

## What a thing can do

`t = L.thing('name')`, then `t.sketch(...)`, `t.fill(...)`, `t.write(...)` draw into it, and it moves as one piece. All moves start now and take `T` seconds. `at=` starts them later, counted from the beginning of the film: `at=L.t+.5` is half a second from now, `at=other.done` when another thing has arrived.

| | |
|---|---|
| `t.fall(floor)` | drops until its lowest point touches the height `floor`; thud, dust, a small bounce |
| `t.slide(dx, dy)`, `t.to(x, y)` | glides; `even=True` keeps one speed |
| `t.orbit(cx, cy, turns=-1, T=7, trail='white')` | round a point; minus = clockwise; a trail leaves dashes behind |
| `t.along(kit.smooth([...]), T=2, turn=True, trail='blue')` | follows a line that starts at its middle |
| `t.spin(360, T=3)`, `t.swing(x, y, 60)`, `t.shake()` | turns; hangs from (x, y) like a pendulum or a door; trembles |
| `t.scale(1.6)`, `t.fade()` | grows or shrinks; is blown away with a breath. `sudden=True` makes a bang of a slide or a scale |
| `t.stretch(.3)`, `t.beat(1.2, 1.2, period=.9)` | squeezed or pulled in one direction (width, height); swells and shrinks again and again: a heart, lungs, wings |

`kit` has shapes (line, path, smooth, circle, arc, arrow, wave, dots, disc, box, axes …) and more than thirty finished pictures (sun, earth, crater_moon, cloud, tree, rocket, person, eye, brain, atom, magnet, coin …). **Read `references/drawing.md` before you draw** anything beyond the example: it has every name, size and a way to draw what is missing.

## What makes a clip good

- **One idea.** If the sentence needs an "and also", make two clips, or give each part a board of its own in the hall. `references/ideas.md` shows 22 topics cut down to a title, a movement and a sentence. Read it when the idea is still vague.
- **The movement is the explanation.** The apple falls, the Moon is pulled and moves sideways, the ice floats up. If the drawing would say the same without moving, look for the cause and let that move.
- **Few words, spoken by the chalk.** At most about eight words after the title, short everyday ones. Read them aloud: they should make sense to a ten-year-old.
- **20 to 28 seconds.** Title 6 (8 on two lines), drawing 5 to 8, movement 1 to 7, sentence 4 to 7, rest 3. If it is longer, draw less. Up to about twelve strokes is plenty.
- **The camera shows what is being drawn.** One `look` before each new part; no more than three or four in a clip. Let it arrive before something moves (`L.wait(.4)`), or the eye does not know where to look.
- **Choose the room by the topic.** Day for everyday life, plants, weather, the body, machines. Night for space, sleep, the deep sea, light and quantum things. The hall for topics with several steps.

## If something is wrong

- **`CHECK: the chalk is out of the picture`**: put `L.look(...)` before that stroke, with a larger margin, or `L.wait(.3)` after the look.
- **`CHECK: … moves outside the picture`**: nobody sees that movement. Look at the thing and its goal together, or write the sentence with `view='board'`.
- **`CHECK: the camera jerks`**: two views follow too quickly. Leave one out, or put `L.wait(.5)` between them.
- **`CHECK: nothing happens between …`**: shorten the wait, or let the hand write while something moves.
- **`LAYOUT: … touches …`, `… off the board`**: move or shrink the drawing; the words look after themselves.
- **`TITLE`, `TEXT`**: the words do not fit. The message says whether to take shorter lines or fewer lines.
- **A letter is missing** (`no handwriting for …`): the hand knows Latin letters with accents, digits, Greek, the usual maths signs, `$ € £ ¥ ₹ ¢ → ↑ ✓`. Draw anything else with shapes.
- **Film stopped halfway**: run the same command again.
- **No space left**: a clip's `work` folder can go once the film is finished.

Made by kafalsh (x.com/kafalsh). Licence: PolyForm Perimeter 1.0.0, see `LICENSE.md`.
