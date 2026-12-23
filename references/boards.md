# Big topics: four boards that slide

`META = dict(title='The life of a star', room='hall')` films in a lecture hall: two pairs of black boards side by side in aluminium frames, each pair one above the other. When a board is full it is pushed up, and the fresh one behind it comes down in front of the chalk, with the rumble of the rails. At the end the camera steps back, and all four boards tell the whole story from left to right.

## When

Take the hall when the topic has **three or four steps and each needs a drawing of its own**: a life from start to end, a process, a proof, causes and effects, three or four things to compare. If one drawing can carry it, make a clip in `day` or `night`: it is quicker to film and easier to remember. A film in the hall runs one to two minutes, 15 to 30 seconds for each board.

## How

Every board has its own middle and is as large as the boards of the other rooms: chalk from x -116 to 116 and y -61 to 61, words on the left half, the drawing on the right. Boards are numbered as they are used: 1 (left), 2 (left), 3 (right), 4 (right). In the last picture 1 hangs above 2, and 3 above 4.

| | |
|---|---|
| `L.next()` | on to a fresh board: the full one goes up, the next one comes down, 2.5 seconds. It returns the number of the new board. With all four full, the oldest comes back and is wiped |
| `L.next(beside=True)` | the fresh board beside this one, without sliding: for comparing two things |
| `L.look(2)`, `L.look(1, 2)` | the camera looks at board 2, or at two boards together |
| `L.back(1)` | board 1 comes back to the chalk and the film goes on there: a question from the start is answered, a wrong idea is crossed out |
| `L.board()`, `L.whole()` | the whole board the chalk is on; the whole hall |
| `L.title('Fusion')` | on a later board a heading: written without the extreme close-up. For a heading in the colour of its topic, with its lines close under it, as in `examples/star.py`: `L.write('2 Fusion', -106, 30, 12, 'orange')`, then `L.sentence(..., view=None, size=8, y=...)` |
| `L.wipe()` | cleans only the board the chalk is on |
| `L.finish()` | chalk down, and back until all four boards are in the picture |

```python
def clip(L):
    L.title('Bread')                        # board 1: the opening, close to the chalk as always
    ...                                     # drawing, movement, a few words
    L.next()                                # it slides up, board 2 comes down
    L.title('Yeast eats')
    ...
    L.next(); ...                           # board 3, on the right
    L.look(2, 3)                            # both steps together, for a second at least
    L.next(); ...                           # board 4
    L.finish()
```

Things that move stay on their board and slide along with it. To draw into one again, go back to its board first.

## What makes four boards good

- **One board, one step, one thing that moves.** Plan it as four lines before you write code. If two lines say the same, it is one board. If a line has an "and", it is two.
- **Few words**: a heading of one to three words and up to six more. When the order matters, **number the headings**, `1 Birth`, `2 Long life`: in the last picture people read in rows, but the boards were filled column by column. The numbers show the way.
- **Write large**: headings 11 to 14, everything else 7 to 9. In the last picture the boards are small, and under 6.5 nobody can read a word on a phone.
- **One colour, one meaning**, and three or four colours are enough for a whole film.
- **The same thing looks the same on every board**, in colour and shape, so that people recognise it when it comes back larger, older or broken.
- **Look back once**, with `L.look(1, 2)` or `L.back(1)`. That is what several boards are for.
- **Leave the last picture alone** for three seconds: somebody will stop the film there and read.

`check` and `film` print the time and the heading of every board: chapters for the description, if the film goes to YouTube. A board without a heading gets a name with `L.next(name='Giant')`.

`examples/star.py` is a complete film on four boards.
