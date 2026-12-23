# silent-chalkboard

**Ask Claude a question. It answers in chalk, on film, without saying a word.**

[![Chalk writes "moves sideways as gravity pulls it in" while a chalk Moon circles a chalk Earth. Then the camera steps back into a night observatory with a brass telescope.](media/the-moon.gif)](media/the-moon.mp4?raw=true)

The GIF is missing the best part: the scratch of the chalk. **[Download the whole clip with sound](media/the-moon.mp4?raw=true)** (MP4, 26 seconds, 35 MB) and put your headphones on.

This is a skill for Claude. You type a topic. Claude finds the one thing that has to move, draws it, films it and hands you an MP4. No voice, no music, no AI video model. Code draws every stroke, throws every grain of dust and works out every tap, so the letters never come out garbled and there are no video credits to buy.

## What it makes

A clip of 20 to 30 seconds, 1920 × 1080, 60 frames a second:

1. **A title, much too close.** The chalk fills the screen and the grains fly.
2. **A drawing that moves.** The apple drops. The Moon goes round. The movement *is* the explanation.
3. **One short sentence.** About eight words that say why.
4. **A step back.** The camera pulls away until the board hangs in its room.

![Extreme close-up: a stick of white chalk drags a rough white line across a dark board, and dust falls from it](media/close-up.jpg)

There are three rooms to film in:

| `day` | `night` | `hall` |
|:---:|:---:|:---:|
| ![A sunny classroom with a green chalkboard and a clock. An apple has landed on the Earth.](media/room-day.jpg) | ![An observatory at night with a brass telescope, an oil lamp and the Moon in the window](media/room-night.jpg) | ![A lecture hall with four sliding blackboards that show the life of a star](media/room-hall.jpg) |
| A sunny classroom. A clock ticks, a few birds outside. | An observatory. Crickets and a small lamp. | A lecture hall with four boards that slide on their rails. |

The hall is for topics that are too big for one board: one step on each, and all four together in the last shot.

## How it works

**1. Claude plans four lines.** The title, the thing that moves, the sentence, the room.

**2. It writes a very small Python file.** This is a complete clip:

```python
import kit
META = dict(title='Gravity', room='day')

def clip(L):
    L.title('Gravity')
    L.look((10, -57, 114, 50))
    L.sketch(kit.ground(62, -34, 96))
    apple = L.thing('the apple')
    apple.sketch(kit.apple(62, 26, 26))
    apple.fall(-34); L.until(apple)
    L.sentence('Earth pulls', 'it down.')
    L.finish()
```

**3. It checks its own work.** One command makes a storyboard and complains if the chalk leaves the picture, a drawing touches the words or the camera jerks. Claude looks at the storyboard and corrects it until there is nothing left to complain about.

**4. It films.** A chalk engine in C++ draws every frame into a room built in 3D. The sound is computed from the same strokes, so each tap lands exactly when the chalk does.

## Install it

Pick one.

### Just try it

Open a cloud session at [claude.ai/code](https://claude.ai/code) and paste this:

```text
Install the skill from https://github.com/FarmerCarry/silent-chalkboard
Then make a silent chalkboard clip: why does popcorn pop?
```

That's all. Claude copies the skill into `~/.claude/skills/silent-chalkboard` and gets going. It stays for as long as that session lives.

### Keep it in your Claude account

1. Download **[silent-chalkboard.zip](https://github.com/FarmerCarry/silent-chalkboard/raw/main/silent-chalkboard.zip)** (4.5 MB). Don't unzip it.
2. Open [claude.ai/plugins](https://claude.ai/plugins), press **Add**, then **Upload skill** (some accounts only show **Upload plugin**, that works too), and choose the ZIP.
3. From now on, every new cloud session at [claude.ai/code](https://claude.ai/code) has it. Just ask.

Take that ZIP, not the one behind GitHub's green **Code** button. The green one unpacks to `silent-chalkboard-main`, and Claude wants the folder to have the skill's own name.

### Use Claude Code on your own computer

```bash
git clone https://github.com/FarmerCarry/silent-chalkboard ~/.claude/skills/silent-chalkboard
```

Then start Claude Code and ask. If it's already running and doesn't see the skill, type `/reload-skills`.

## Five prompts to copy

A fresh Claude that had never used the skill got each of these, word for word. The pictures are from the clips it wrote.

**A question, in the classroom**

```text
Make a silent chalkboard clip: why does popcorn pop?
```

<p>
<img src="media/prompts/popcorn-1.jpg" width="32.5%" alt="The chalk writes the W of the title, filling the screen">
<img src="media/prompts/popcorn-2.jpg" width="32.5%" alt="A popcorn kernel in a pan, with three drops of water inside">
<img src="media/prompts/popcorn-3.jpg" width="32.5%" alt="Why popcorn pops. Water inside turns to steam and bursts out: the kernel has become a big white puff">
</p>

**Two words are enough**

```text
chalkboard black holes
```

<p>
<img src="media/prompts/black-holes-1.jpg" width="32.5%" alt="The chalk writes the B of the title, filling the screen">
<img src="media/prompts/black-holes-2.jpg" width="32.5%" alt="A star sends out light. One ray bends, one swings round, one falls into the black hole">
<img src="media/prompts/black-holes-3.jpg" width="32.5%" alt="Black holes. Too close, and not even light gets out">
</p>

**It does money, too**

```text
Explain compound interest in chalk, no talking
```

<p>
<img src="media/prompts/interest-1.jpg" width="32.5%" alt="The chalk writes the first letters of the title, filling the screen">
<img src="media/prompts/interest-2.jpg" width="32.5%" alt="Four new coins rise beside a pile of four">
<img src="media/prompts/interest-3.jpg" width="32.5%" alt="Compound interest. Interest earns interest, too: one coin has become eight after 30 years">
</p>

**Pick the room, and see the storyboard before it films**

```text
Chalk clip: how noise-cancelling headphones work.
Night room, and show me the storyboard before you film.
```

<p>
<img src="media/prompts/headphones-1.jpg" width="32.5%" alt="The chalk writes the N of the title, filling the screen">
<img src="media/prompts/headphones-2.jpg" width="32.5%" alt="Between two headphone cups, a blue wave slides onto a red one">
<img src="media/prompts/headphones-3.jpg" width="32.5%" alt="Noise cancelling. They play the noise upside down">
</p>

**Something bigger, on four sliding boards**

```text
Make a silent chalkboard film about how a caterpillar becomes a butterfly, on four boards
```

<p>
<img src="media/prompts/butterfly-1.jpg" width="32.5%" alt="Board 1, Eat. A yellow caterpillar has nearly finished its leaf">
<img src="media/prompts/butterfly-2.jpg" width="32.5%" alt="Board 4, Fly. An orange butterfly takes off and leaves a dashed trail">
<img src="media/prompts/butterfly-3.jpg" width="32.5%" alt="All four boards together: 1 Eat, 2 Hang, 3 Rebuild, 4 Fly">
</p>

Not happy with something? Say so: `use the night room`, `make the arrow red`, `shorter sentence`. Everything before the change is kept, so the second version is often ready sooner.

More ideas: [22 topics](references/ideas.md), each already cut down to a title, a movement and a sentence.

## What it needs

| | In a cloud session | On your own computer |
|---|---|---|
| **Claude** | A plan with cloud sessions: Pro, Max, Ultra or Team, or an Enterprise seat with Claude Code | Claude Code |
| **Machine** | Everything is already there | Linux with `g++`, an Intel or AMD processor, 1.5 GB of free disk |

- **Money:** no video credits, no keys, no extra account. It only uses your normal Claude usage.
- **Time:** 15 to 30 minutes from your sentence to the finished clip. Four or five of them are filming, on four processor cores. Allow up to an hour for a film on four boards.
- **Downloads:** once per machine it fetches NumPy, SciPy and Pillow by itself, and FFmpeg if you have none. That takes less than a minute.
- **Windows:** the code for it is in here, but it has only ever run in an imitation of Windows, never on a real PC.
- **Mac:** it doesn't run there. Use a cloud session.

## Before you post

- **Read the sentence.** Claude is told to look up what it isn't sure about, but a silent film can't take a mistake back.
- **Play it once.** Claude checks still pictures and measurements. It can't watch or hear the film.
- **It's always wide (16:9).** There is no upright version for Shorts or Reels.
- **It writes Latin letters with accents, Greek, digits and maths.** Not Arabic, Chinese, Cyrillic or Hindi yet.
- **You see the chalk, never a hand.**

## Credits

**Fonts:** none. The handwriting is a set of pen strokes drawn for this skill. The one exception is the numbers on the classroom clock, which were rendered in Liberation Serif Bold (SIL Open Font License). They're part of the picture, the font itself isn't in here.

**Sounds:** no recordings. Chalk, clock, birds, crickets, lamp and sliding boards are all computed while the film is made.

**Rooms:** modelled from scratch in Blender. The photographed surfaces on them and the stars in the window come from [Poly Haven](https://polyhaven.com), which gives everything away under CC0:

- Oak Veneer 01, Oak Veneer 02, Walnut Veneer and Rosewood Veneer1 by Jenelle van Heerden
- Dark Wood by Dario Barresi, Dimitrios Savva and Rico Cilliers
- Plastered Wall and Painted Plaster Wall by Amal Kumar
- Medieval Wall 01 and Brown Leather by Rob Tuytel
- Rogland Clear Night by Greg Zaal

**Tools it leans on:** [NumPy](https://pypi.org/project/numpy/), [SciPy](https://pypi.org/project/scipy/), [Pillow](https://pypi.org/project/pillow/) and FFmpeg (through [imageio-ffmpeg](https://pypi.org/project/imageio-ffmpeg/) where it's missing).

## Licence

[PolyForm Perimeter 1.0.0](LICENSE.md). Use the skill for anything you like, videos that earn you money included, and change it as you wish. The one thing you may not do is offer others a product that competes with it, paid or free.

That's the short version. The [full text](LICENSE.md) is the one that counts. The Poly Haven surfaces and stars stay CC0.

Made by **kafalsh** · [x.com/kafalsh](https://x.com/kafalsh)
