# Soundlight Garden

A small Python garden game. Plant pixels with the mouse and use your voice to help them grow.

## Introduction

The idea is to give the player a simple way to change a world that follows its own rules. Clicking adds or removes a cell. Speaking or humming changes the sunlight level, which changes the cell colours and the rules for growth.

The garden updates once per second. The goal is to fill at least 60% of the grid with living cells. When this happens, the game shows "You win!" and pauses. **EXAMPLE** or **CLEAR** resets the win state so the player can try again.

The window shows the sound level, current rules, generation number, living-cell count and coverage. It starts paused with an example pattern.

## Background

The starting point is Conway's Game of Life, described by Gardner (1970). Each cell has eight neighbours. A living cell survives with two or three living neighbours. An empty cell becomes alive with exactly three. All cells update together, using the previous generation.

Soundlight Garden keeps these rules when the room is quiet. As sound gets stronger, more neighbour counts allow cells to survive or be born. The cells also change from green towards gold. This gives the player a visible response before the next generation appears.

The garden is a way to think about sound as energy. It is not a model of how real plants grow.

## Run and interact

Use Python 3.10 or later on a desktop computer with a working microphone. Open a terminal in the project folder:

```bash
conda activate coding-week1
python -m pip install -r requirements.txt
python src/main.py
```

The first command selects the existing course environment. Skip it if you are using a different Python environment.

On the development Mac, use `pythonw src/main.py` if `python` does not open a usable window. The course environment has the Conda `python.app` package installed. Other desktop setups normally use `python`. The program needs a desktop window and microphone permission.

1. Click **ENABLE / RECALIBRATE MIC**. Allow microphone access if asked, then stay quiet for two seconds.
2. Speak or hum. Check that the sunlight bar and cell colours respond.
3. Click **START** to let the garden grow. Try speaking and then staying quiet.
4. Click cells to plant or remove them. Use **PAUSE** to edit without the cells changing.
5. Use **EXAMPLE** to restore the starting pattern or **CLEAR** to empty the garden. Both pause the game and reset a win.

Space starts or pauses, C clears, and Esc closes the program. The game waits for the microphone to be ready before it can start. If the microphone stops, the game pauses and shows a retry message.

If the sound response is too weak or too sensitive, adjust `SOUND_RANGE` in `src/signal_input.py`. A smaller value makes it more sensitive.

## Implementation

### System architecture

```text
Microphone samples
        |
Average amplitude and smoothing
        |
Subtract background and scale to 0-1
        |
Sunlight level -> growth rules and colour
        |
Mouse -> edit grid -> next generation -> display
```

The code has three files:

- `src/signal_input.py`: `SoundInput` reads and processes microphone data.
- `src/model.py`: `LifeGrid` stores the cells and calculates each new generation.
- `src/main.py`: connects the input and grid, draws the window and handles controls.

The classes keep the sound data and grid data separate. Functions pass values between them. Inheritance is not needed for these two different jobs.

### Signal Processing

The program uses sounddevice to read one audio channel from the default microphone. It uses the device's sample rate and collects data in blocks of about 0.1 seconds.

For each block, it calculates the mean absolute amplitude. This is a simple measure of the sound level. Taking the absolute value stops positive and negative samples from cancelling each other out:

```python
total = 0.0
for sample in samples:
    total += abs(float(sample))
return total / len(samples)
```

The audio callback passes on the latest block level. The program does not keep the raw audio.

The first two quiet seconds give a background level. During play, the program averages the latest five block levels to reduce sudden changes. With regular input, this covers about half a second.

It then subtracts the background, divides by `SOUND_RANGE` and limits the result to 0-1:

```python
sunlight = max(0.0, min(1.0, (volume - noise_floor) / SOUND_RANGE))
```

This value is the sunlight level. It is a relative sound measurement, not decibels or the computer's microphone-volume setting. The only input mode is the live microphone.

### Cellular Automata

The world has 22 rows and 30 columns. A list of lists stores the cells: 0 means empty and 1 means alive. Space outside the grid counts as empty. The edges do not wrap around.

The sunlight level selects one of three rules:

| Sunlight | Mode | Living cell survives with | Empty cell is born with |
| --- | --- | --- | --- |
| Below 15% | QUIET | 2-3 neighbours | Exactly 3 neighbours |
| 15% to below 55% | VOICE BOOST | 2-7 neighbours | 2-3 neighbours |
| At least 55% | FULL BLOOM | 1-7 neighbours | 1-3 neighbours |

Other cells become or stay empty. There is no random choice in these rules. The function in `src/model.py` returns the mode name and the minimum and maximum counts for survival and birth:

```python
def rules_for_light(sunlight):
    if sunlight < 0.15:
        return "QUIET", 2, 3, 3, 3
    if sunlight < 0.55:
        return "VOICE BOOST", 2, 7, 2, 3
    return "FULL BLOOM", 1, 7, 1, 3
```

Nested loops visit each row and column. For each cell, the program counts its neighbours and checks the right rule:

```python
neighbors = self.count_neighbors(row, col)
if self.cells[row][col] == 1:
    alive = survive_min <= neighbors <= survive_max
else:
    alive = birth_min <= neighbors <= birth_max
next_row.append(int(alive))
```

The new rows are stored in `next_cells`. Only when every cell has been checked does `self.cells = next_cells` replace the old grid. This means an early update cannot affect another cell in the same generation.

### Interface Design

The sound value is passed to `grid.update(signal.sunlight)` to select the growth rules. The same value sets the cell colour:

```python
live_color = tuple(int(a + (b - a) * signal.sunlight)
                   for a, b in zip(quiet_color, loud_color))
```

This blends green `(119, 184, 149)` into gold `(255, 196, 111)` as sunlight increases. Colour responds as new sound measurements arrive, including while paused. Cell states change once per second while the game is running.

The right panel lists all three rules and highlights the active one. This helps the player see what the sound is doing. Sound changes the rules for the whole garden; it does not recognise words or choose individual cells.

Pygame draws each cell as a rectangle. Mouse coordinates are divided by the cell size to find the row and column. Clicks outside the grid are ignored.

When coverage reaches 60%, the game saves the win state, shows "You win!" and pauses. The player can reset with **EXAMPLE** or **CLEAR**.

## Results

Automated checks compared all 512 possible 3-by-3 starting grids in each of the three modes against a separate rule calculation. All 1,536 comparisons passed. Other checks covered the sound thresholds, five-block average, background subtraction and clearing sunlight when input stops.

Checks through the main program also covered starting before the microphone is ready, starting and pausing, editing cells, loading the example, clearing the grid and closing the program. The win check confirmed that reaching 60% pauses the game and that a reset allows another attempt.

An earlier test on the development Mac received 34 microphone blocks and completed calibration. The recorded demonstration shows all three sound modes, growing patterns and the final win pause. This is evidence from one setup, not a test of sensitivity in every room.

A separate model test used the same 17 starting cells with quiet input and full sunlight. It ran for ten generations without the interface's win pause so the two rules could be compared:

| Generation | Quiet light 0 | Full light 1 |
| --- | --- | --- |
| 0 | 17 | 17 |
| 1 | 18 | 72 |
| 2 | 19 | 151 |
| 3 | 21 | 227 |
| 4 | 20 | 274 |
| 5 | 21 | 339 |
| 6 | 24 | 363 |
| 7 | 23 | 379 |
| 8 | 30 | 426 |
| 9 | 23 | 417 |
| 10 | 23 | 416 |

With full sunlight, this starting pattern first passes 60% at generation 8: 426 of 660 cells, or about 64.5%. The actual game pauses there. Generations 9 and 10 in the table belong to the model test only.

These images show the actual program drawn with fixed test inputs. They are not live-microphone screenshots. The quiet image is generation 10, and the full-light image is the winning generation 8.

![Quiet input after ten generations](images/low-sunlight.jpg)

![Full sunlight at the winning generation](images/high-sunlight.jpg)

This example shows that the sound-controlled rules change the result. It does not mean louder sound always produces more living cells. Some patterns stay stable, while others become too crowded.

[Watch the real-time demonstration (37 seconds, with sound)](https://soundlight-garden-muyao-demo.operationteam4.chatgpt.site). The public video page plays in a browser without downloading the project.

The video starts during calibration. It shows mouse planting, changes between the three sound modes, the garden growing and the win pause. Around 11-12 seconds, FULL BLOOM changes to VOICE BOOST. Quiet moments show QUIET.

The first ten seconds of the original recording were removed to focus on the interaction. The rest of the video and audio stay in their original order. The original MOV is kept separately as a backup. The smaller MP4 is included in `media/` so it can be viewed or downloaded with the repository.

## Reflection

The early version worked more like a demonstration than a game. It used only mouse input and updated four times per second. The patterns changed too quickly to add cells comfortably. Slowing it to one update per second gave more time to watch and respond.

The next change was to make sound affect both colour and growth rules. Colour gives quick feedback, while changes in the pattern take longer to see. The automatic sunlight mode was later removed so the player only needs to understand the microphone input. Adding a 60% target gave the interaction a clear ending.

The recording shows the player planting cells, changing the sound level and reaching the goal. Mouse planting also helps to win, so the coverage does not measure sound control or player skill on its own. A new player may still need an explanation of the neighbour rules. The game has not yet been tested with the tutor or other players.

Background noise is a limitation. Calibration and smoothing help, but the sensitivity may need adjusting in a different room. Small changes near a sound threshold can also lead to different patterns later. Even in FULL BLOOM, cells die with no neighbours or with eight neighbours. An empty grid needs planting, and a stable pattern may stop changing visibly.

A useful next step would be a sensitivity slider and a short playtest with new players. This would help show whether the sound response and three rule levels are easy to understand.

## Course knowledge used

| Material | Application |
| --- | --- |
| Variables, Booleans, lists and tuples | States, dimensions, pause status, audio history, coordinates |
| Conditions and Boolean operators | Sound thresholds, neighbour ranges, boundary checks and target feedback |
| Nested for loops | Visit cells, count neighbours, calculate amplitude |
| While loops and time | Run the application and advance once per second |
| Functions, parameters, returns and modules | Pass the sunlight parameter and organise input, model and display |
| Signals, rectification, windows and moving averages | Extract a smooth amplitude feature from live sound |
| Classes, constructor and self | LifeGrid and SoundInput maintain their own state and operations |
| Exceptions and finally | Display input errors and release microphone and window resources |

Pygame and sounddevice provide new window and streaming APIs. The core rules and processing use the programming concepts practised in the course.

## AI assistance

AI assistance was used for technical guidance on third-party library APIs beyond the Python material covered in class:

- **Pygame:** window rendering, fonts, buttons and mouse-event handling.
- **sounddevice:** microphone setup, live audio streams and audio-sample acquisition.

The project applies Python concepts learned in class, including variables, lists, conditions, loops, functions and classes, alongside the signal-processing concepts covered in the course.

## References

- Manz, D. and Yi, X. (2026) *Coding for Robotics 2026–2027 Project Brief*. https://moodle.arts.ac.uk/mod/resource/view.php?id=1777728.
- Gardner, M. (1970) 'Mathematical Games', *Scientific American*, 223(4), pp. 120–123. https://www.ibiblio.org/lifepatterns/october1970.html.
- Pygame contributors. *Pygame documentation*. https://www.pygame.org/docs/.
- sounddevice contributors. *Streams using NumPy arrays*. https://python-sounddevice.readthedocs.io/en/0.5.3/api/streams.html.
