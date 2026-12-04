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

Run manually:

```bash
python3 a_maze_ing.py config.txt          # terminal display
python3 a_maze_ing.py config.txt mlx      # MiniLibX window
```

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

Any error (missing file, unknown or duplicate key, invalid value, entry/exit
out of the maze or on the "42", ...) is reported with a clear message. If the
maze is too small for the "42", it is generated without it and a message is
printed.

### Output file

One hex digit per cell, row by row (bit 0 = North, 1 = East, 2 = South,
3 = West; a set bit means a closed wall). Then an empty line, the entry, the
exit and the shortest path as `N`/`E`/`S`/`W` letters.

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

The generation logic is a single class, `MazeGenerator`, in the standalone
`maze` package. It can be imported in another project:

```python
from maze import MazeGenerator

motif = ["#.#.###", "#.#...#", "###.###", "..#.#..", "..#.###"]

gen = MazeGenerator()
gen.parse_config("config.txt")             # or only custom values:
gen.custom_config(width=30, height=20, seed=4, perfect=False)
gen.grid_gen(motif)                        # empty grid + "42"
gen.check_entry_exit()
gen.path_gen()                             # perfect maze
if not gen.perfect_mode:
    gen.braid()                            # loops, no dead ends
gen.close_motif()
gen.solve()                                # shortest path (BFS)
gen.write_in_file()                        # hex grid
path = gen.write_eof()                     # entry, exit, path -> "EESSW..."
```

- **Custom parameters**: `custom_config(**kwargs)` overrides any key (size,
  entry, exit, seed, ...); `reset_config()` goes back to the file values.
- **Structure and solution**: the maze is written to `OUTPUT_FILE` (format
  above); `write_eof()` returns the solution as a string of `N/E/S/W`;
  `get_width`, `get_height`, `get_start_pos`, `get_end_pos` and
  `get_motif_coords` give the main information.

`generate_maze(config_file, reset_seed, overrides)` in `maze/generation.py`
runs all these steps at once.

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

**Use of AI**: AI assistants were used for generate this README, for explain the MLX functioning and to resolve a driver bug
We also use it a little bit for some of the docstring
