*This project has been created as part of the 42 curriculum by habretag, qhubert.*

# A-Maze-ing

## Description

A-Maze-ing is a maze generator written in Python. From a configuration file,
it generates a random (but reproducible) maze, writes it to a file using one
hexadecimal digit per cell, and displays it either in the terminal or in a
MiniLibX window.

Every maze contains a visible **"42"** made of fully closed cells, and two
generation modes are available:

- **Perfect** (`PERFECT=True`): exactly one path between any two cells.
- **Pac-Man board** (`PERFECT=False`, default): every corridor is reachable,
  the corners and the centre are open, there are several independent routes
  (loops) and dead ends are removed whenever possible.

The shortest path from the entry to the exit is computed and written to the
output file.

## Instructions

Requirements: Python 3.10+, `pip`.

```bash
make install      # install the dependencies (MiniLibX wheel in libs/)
make run          # run with the default config.txt
make lint         # flake8 + mypy
make clean        # remove caches
```

Run manually (the configuration file is the only argument):

```bash
python3 a_maze_ing.py config.txt
```

The display is chosen with the `DISPLAY` key of the configuration file:
`DISPLAY=TERM` for the terminal, `DISPLAY=MLX` for the MiniLibX window. Any
other value prints a warning and falls back to the terminal.

**Terminal display**: a menu lets you regenerate the maze, show/hide the
shortest path, change the colours of the walls, of the "42" and of the path,
regenerate with a custom configuration, or write the displayed maze to a file.

**MiniLibX display**: `R` regenerate, `P` show/hide the path, `C` change the
wall colour, `M` change the "42" colour, `Q` / `Esc` quit.

> On machines with an unsupported integrated GPU, the MiniLibX (Vulkan) display
> can be unstable. Forcing the NVIDIA driver usually helps:
> `VK_DRIVER_FILES=/usr/share/vulkan/icd.d/nvidia_icd.json make run`

### Configuration file

One `KEY=VALUE` per line, lines starting with `#` are ignored, spaces around
`=` are allowed. Coordinates are `x,y` (column, row), starting at 0.

| Key           | Mandatory | Description                       | Example           |
|---------------|-----------|-----------------------------------|-------------------|
| `WIDTH`       | yes       | Number of columns (> 0)           | `WIDTH=20`        |
| `HEIGHT`      | yes       | Number of rows (> 0)              | `HEIGHT=15`       |
| `ENTRY`       | yes       | Entry cell                        | `ENTRY=0,0`       |
| `EXIT`        | yes       | Exit cell (≠ entry)               | `EXIT=19,14`      |
| `OUTPUT_FILE` | yes       | Output file (≠ config file)       | `OUTPUT_FILE=maze.txt` |
| `PERFECT`     | yes       | `True` or `False`                 | `PERFECT=True`    |
| `SEED`        | no        | Integer seed, for reproducibility | `SEED=42`         |
| `DISPLAY`     | no        | `TERM` (default) or `MLX`         | `DISPLAY=MLX`     |

Any error (missing file, unknown or duplicate key, invalid value, entry/exit
out of the maze or on the "42", ...) is reported with a clear message. If the
maze is too small for the "42", it is generated without it and a message is
printed.

### Output file

One hex digit per cell, row by row (bit 0 = North, 1 = East, 2 = South,
3 = West; a set bit means a closed wall). Then an empty line, the entry, the
exit and the shortest path as `N`/`E`/`S`/`W` letters.

### Checking a maze

The output file can be checked with the `maze_analyzer.py` script provided
with the subject:

```bash
python3 maze_analyzer.py maze.txt                     # coherence + mode
python3 maze_analyzer.py maze.txt --max-dead-ends 0   # no-dead-end bonus
```

On 171 random mazes (sizes from 2x2 to 45x35, random entry/exit and seeds),
every `PERFECT=True` maze is reported as a *perfect maze*, and every
`PERFECT=False` maze as *Pac-Man-usable* with no real dead end (bonus grade).

## Maze generation algorithm

1. All cells start with their 4 walls closed; the "42" cells are marked as
   forbidden.
2. **Iterative recursive backtracker** (depth-first search with a stack): from
   the entry, walk to a random unvisited neighbour and break the wall between
   both cells (on both sides), or pop the stack on a dead end. This produces a
   perfect maze where every cell is reachable.
3. **Braiding** (only when `PERFECT=False`): each dead end gets one more wall
   opened, preferably towards another dead end. An opening is cancelled if it
   would create a 3x3 open area. Only the dead ends enclosed by the "42" remain.
4. **BFS** finds the shortest path from the entry to the exit.

**Why this algorithm?** The backtracker is simple to implement and to explain,
guarantees full connectivity, and naturally avoids wide open areas (it creates
long corridors). Braiding a perfect maze is the easiest way to get a playable
board with loops while keeping those properties. BFS is the natural choice
for a shortest path on a grid where every move costs 1.

## Reusable code

The maze generation and solving logic is provided by the reusable `mazegen`
Python distribution. The importable Python module is named `maze`. It can be
installed in another project with `pip` and does not depend on the display,
MiniLibX or the project's `ansi_code.py`.

### Build and install

From the repository root, build the wheel with:

```bash
python -m pip install --upgrade build
python -m build --wheel
```

Install the generated wheel (the build output is placed in `dist/`):

```bash
pip install dist/mazegen-1.0.0-py3-none-any.whl
```

### Basic usage

```python
from maze import MazeGenerator

motif = ["#.#.###", "#.#...#", "###.###", "..#.#..", "..#.###"]

gen = MazeGenerator()
gen.custom_config(width=30, height=20, entry="0,0", exit="29,19",
                  seed=4, perfect=True, output_file="maze.txt")
gen.grid_gen(motif)
gen.check_entry_exit()
gen.path_gen()
gen.close_motif()

maze_structure = gen.grid  # list of rows containing integer wall bitmasks
solution = gen.path         # list of [row, column] positions
gen.write_in_file()
solution_directions = gen.write_eof()  # N/E/S/W path string; appends metadata
```

### Parameters and returned data

- **Custom parameters**: `custom_config(**kwargs)` accepts configuration keys
  such as `width`, `height`, `seed`, `entry`, `exit`, `perfect` and
  `output_file`. Values are validated using the same rules as the config file.
  Keys that are not given keep their current value: when you change the size,
  also give `entry` and `exit`, since the default exit is the corner of a
  50x50 maze.
- **Structure**: `gen.grid` returns a defensive copy of the grid. Each cell is
  an integer bitmask for closed walls: north=1, east=2, south=4, west=8.
- **Solution**: `gen.path` returns a defensive copy of the solution as
  `[row, column]` positions. `write_eof()` returns the corresponding
  `N/E/S/W` direction string and appends the entry, exit and solution to the
  configured output file.
- **Dimensions and endpoints**: `get_width`, `get_height`, `get_start_pos`,
  `get_end_pos` and `get_motif_coords` expose additional maze information.

For a non-perfect maze, set `perfect=False`, call `braid()` after `path_gen()`,
and then call `solve()` to compute the shortest solution with BFS.

The convenience function `generate_maze(config_file, reset_seed, overrides)`
(importable from `maze`) runs all these steps from a configuration file.

## Advanced features

- **Two displays**: terminal (ANSI colours) and MiniLibX window, chosen with
  the `DISPLAY` key.
- **No dead end** in `PERFECT=False` mode besides the cells enclosed by the
  "42" (the no-dead-end bonus, checked with `maze_analyzer.py`).
- **Terminal menu extras**: change the path colour, regenerate with a custom
  configuration typed at runtime, and write the displayed maze to a file.
- **Custom configuration from code**: `custom_config()` / `reset_config()`.

## Team and project management

| Member   | Role |
|----------|------|
| habretag | Maze generator: config parsing and error handling, backtracker, "42" pattern, braiding, BFS solver, output file |
| qhubert  | Displays (terminal and MiniLibX), menus and user interactions, Makefile, project structure |

- **Planning**: we first agreed on the output file format so that the
  generator and the display could be built in parallel. The generator came
  first (perfect mode), then the display; the Pac-Man mode, the MiniLibX
  display and the error handling were added afterwards.
- **What worked well**: the hexadecimal file as the only interface between
  both parts; frequent small commits.
- **What could be improved**: agree earlier on the coordinate convention
  (`x,y` vs `row, column`), and test the MiniLibX display on several machines
  sooner.
- **Tools**: Git/GitHub, VS Code, flake8, mypy, autopep8.

## Resources

- [Maze generation algorithms (Wikipedia)](https://en.wikipedia.org/wiki/Maze_generation_algorithm)
- [Jamis Buck, *Maze algorithms*](https://weblog.jamisbuck.org/under-the-hood/)
  and the "braid mazes" chapter of *Mazes for Programmers*
- [Breadth-first search (Wikipedia)](https://en.wikipedia.org/wiki/Breadth-first_search)
- MiniLibX manual pages shipped with the `mlx` package (`mlx/docs`)
- [Python `collections.deque`](https://docs.python.org/3/library/collections.html#collections.deque)

**Use of AI**: AI assistants were used to generate this README and the LICENCE, to explain how
the MiniLibX works and to solve a graphics driver bug. We also used it a little
for some of the docstrings.
