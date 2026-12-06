"""Maze generator: config parsing, generation, solving."""

from random import choice, randint, shuffle, seed
from sys import stderr
from os.path import realpath
from collections import deque


def get_error(message: str) -> str:
    """Return a plain error message without project-specific formatting."""
    return message


class MazeGenerator:
    """Generate, solve and write a maze.

    Each cell is an int whose bits are its closed walls (N=1, E=2, S=4,
    W=8). Positions are stored as [row, column]; the config file and the
    output file use x,y.
    """

    DIRECTIONS: tuple[tuple[int, int, int, int], ...] = (
        (-1, 0, 1, 4), (0, 1, 2, 8), (1, 0, 4, 1), (0, -1, 8, 2)
    )
    MANDATORY_KEYS: set[str] = {
        "WIDTH",
        "HEIGHT",
        "ENTRY",
        "EXIT",
        "OUTPUT_FILE",
        "PERFECT",
    }
    ALLOWED_KEYS: set[str] = MANDATORY_KEYS | {"SEED", "DISPLAY"}

    def __init__(
        self, width: int = 50, height: int = 50, filename: str = "maze.txt"
    ) -> None:
        """Create a generator with default settings.

        Args:
            width: Number of columns.
            height: Number of rows.
            filename: Output file.
        """
        self.__width: int = width
        self.__height: int = height
        self.__grid: list[list[int]] = []
        self.__path: list[list[int]] = []
        self.__entry: list[int] = [0, 0]
        self.__end: list[int] = [height - 1, width - 1]
        self.__filename: str = filename
        self.__perfect: bool = True
        self.__seed: int | None = None
        self.__file_config: dict[str, str] = {}
        self.__config_path: str | None = None

    def grid_gen(self, motif: list[str]) -> None:
        """Create a grid with every wall closed and place the "42".

        The pattern cells are marked -1 so that the generation skips them.
        If the maze is too small, the pattern is skipped with a message.

        Args:
            motif: Pattern rows, '#' for a closed cell.
        """
        m_w: int = len(motif[0])
        m_h: int = len(motif)

        self.__grid = [
            [15 for _ in range(self.__width)] for _ in range(self.__height)
        ]
        d_x: int = self.__width // 2 - (len(motif[0]) // 2)
        d_y: int = self.__height // 2 - (len(motif) // 2)

        if (
            d_x < 1
            or d_y < 1
            or d_x + m_w - 1 > self.__width - 2
            or d_y + m_h - 1 > self.__height - 2
        ):
            print(
                get_error("Maze too small for the 42 pattern, skipping it"),
                file=stderr,
            )
            return

        for dy in range(m_h):
            for dx in range(m_w):
                if motif[dy][dx] == "#":
                    self.__grid[d_y + dy][d_x + dx] = -1

    def entry_and_exit(self) -> None:
        """Pick a random entry and exit, outside the "42"."""
        stop: bool = False

        while not stop:
            self.__entry = [
                randint(0, self.__height - 1),
                randint(0, self.__width - 1),
            ]
            if self.__grid[self.__entry[0]][self.__entry[1]] == -1:
                continue
            else:
                stop = True

        stop = False

        while not stop:
            self.__end = [
                randint(0, self.__height - 1),
                randint(0, self.__width - 1),
            ]
            if (
                self.__grid[self.__end[0]][self.__end[1]] == -1
                or self.__end == self.__entry
            ):
                continue
            else:
                stop = True

    def write_in_file(self) -> None:
        """Write the grid in the output file, one hex digit per cell."""
        with open(self.__filename, "w", encoding="utf-8") as f:
            for i in range(len(self.__grid)):
                f.write(
                    "".join(
                        format(valeur, "X").lower()
                        for valeur in self.__grid[i]
                    )
                )
                f.write("\n")

    def write_eof(self) -> str:
        """Append the entry, the exit and the path to the output file.

        Returns:
            The path as N/E/S/W letters.
        """
        with open(self.__filename, "a", encoding="utf-8") as f:
            f.write("\n")
            f.write(f"{self.__entry[1]},{self.__entry[0]}\n")
            f.write(f"{self.__end[1]},{self.__end[0]}\n")

            path_str: str = ""
            for i in range(len(self.__path) - 1):
                dl: int = self.__path[i + 1][0] - self.__path[i][0]
                dc: int = self.__path[i + 1][1] - self.__path[i][1]
                if dl == -1:
                    path_str += "N"
                elif dl == 1:
                    path_str += "S"
                elif dc == -1:
                    path_str += "W"
                elif dc == 1:
                    path_str += "E"
            f.write(path_str + "\n")
        return path_str

    def path_gen(self) -> None:
        """Carve a perfect maze with an iterative backtracker.

        Uses the seed if one is set, and saves the entry-to-exit path.
        """
        stack: list[list[int]] = [list(self.__entry)]

        if self.__seed is not None:
            seed(self.__seed)

        while stack:
            head: list[int] = stack[-1]

            if head == self.__end:
                self.__path = [list(pos) for pos in stack]

            neighbors: list[list[int]] = []

            for dl, dc, bit, bit_opp in MazeGenerator.DIRECTIONS:
                row: int = head[0] + dl
                col: int = head[1] + dc
                if (
                    0 <= row < self.__height
                    and 0 <= col < self.__width
                    and self.__grid[row][col] == 15
                ):
                    neighbors.append([row, col, bit, bit_opp])

            if neighbors:
                row, col, bit, bit_opp = choice(neighbors)
                self.__grid[head[0]][head[1]] &= ~bit
                self.__grid[row][col] &= ~bit_opp
                stack.append([row, col])
            else:
                stack.pop()

    def close_motif(self) -> None:
        """Turn the "42" cells (-1) back into closed cells (15)."""
        for row in range(self.__height):
            for col in range(self.__width):
                if self.__grid[row][col] == -1:
                    self.__grid[row][col] = 15

    def __set_option(self, key: str, value: str) -> None:
        """Check one config value and store it.

        Args:
            key: Config key (WIDTH, ENTRY, ...).
            value: Value as written in the config.

        Raises:
            ValueError: If the key is unknown or the value invalid.
        """
        if key not in MazeGenerator.ALLOWED_KEYS:
            raise ValueError(f"Unknown configuration key: {key}")

        if key == "WIDTH":
            width: int = int(value)
            if width <= 0:
                raise ValueError(get_error("Width must be a positive integer"))
            self.__width = width
        elif key == "HEIGHT":
            height: int = int(value)
            if height <= 0:
                raise ValueError(
                    get_error("Height must be a positive integer")
                )
            self.__height = height
        elif key == "ENTRY":
            values: list[str] = value.split(",")
            if len(values) != 2:
                raise ValueError(
                    get_error("Entry must be in the format 'ENTRY=x,y'")
                )
            x: str
            y: str
            x, y = (item.strip() for item in values)
            self.__entry = [int(y), int(x)]
        elif key == "EXIT":
            values = value.split(",")
            if len(values) != 2:
                raise ValueError(
                    get_error("Exit must be in the format 'EXIT=x,y'")
                )
            x, y = (item.strip() for item in values)
            self.__end = [int(y), int(x)]
        elif key == "OUTPUT_FILE":
            if self.__config_path is not None and realpath(value) == realpath(
                self.__config_path
            ):
                message: str = (
                    "Output file cannot be the same as the configuration file"
                )
                raise ValueError(get_error(message))
            self.__filename = value
        elif key == "PERFECT":
            if value not in ("True", "False"):
                raise ValueError(get_error("PERFECT must be True or False"))
            self.__perfect = value == "True"
        elif key == "SEED":
            self.__seed = int(value)

    def parse_config(self, filename: str) -> None:
        """Read and apply a KEY=VALUE configuration file.

        Args:
            filename: Path of the configuration file.

        Raises:
            ValueError: On a bad line, an unknown, duplicate or missing key,
                or an invalid value.
            OSError: If the file cannot be read.
        """
        self.__config_path = filename
        self.__file_config = {}
        seen: set[str] = set()
        key: str
        value: str

        with open(filename, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    raise ValueError(
                        get_error(f"Invalid configuration line: {line}")
                    )

                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip()

                if key not in MazeGenerator.ALLOWED_KEYS:
                    raise ValueError(
                        get_error(f"Unknown configuration key: {key}")
                    )
                if key in seen:
                    raise ValueError(
                        get_error(f"Duplicate configuration key: {key}")
                    )
                seen.add(key)

                self.__set_option(key, value)
                self.__file_config[key] = value

        missing: list[str] = sorted(MazeGenerator.MANDATORY_KEYS - seen)
        if missing:
            raise ValueError(
                get_error("Missing configuration keys: " + ", ".join(missing))
            )

    def custom_config(self, **kwargs: str | int | bool) -> None:
        """Override some config values (others are kept).

        Args:
            **kwargs: Config keys (any case) and their new values.

        Raises:
            ValueError: If a key is unknown or a value invalid.
        """
        for key, value in kwargs.items():
            key = key.upper()
            self.__set_option(key, str(value))

    def reset_config(self) -> None:
        """Go back to the values of the config file.

        Raises:
            ValueError: If no config file was loaded.
        """
        if not self.__file_config:
            raise ValueError("No configuration file loaded")

        for key, value in self.__file_config.items():
            self.__set_option(key, value)
        if "SEED" not in self.__file_config:
            self.__seed = None

        self.__grid = []
        self.__path = []

    def check_entry_exit(self) -> None:
        """Check that the entry and the exit are valid.

        Raises:
            ValueError: If one is out of the maze, on the "42", or if both
                are the same cell.
        """
        if self.__entry[0] not in range(self.__height) or self.__entry[
            1
        ] not in range(self.__width):
            raise ValueError(
                get_error(f"Entry position {self.__entry} is out of bounds")
            )
        elif self.__end[0] not in range(self.__height) or self.__end[
            1
        ] not in range(self.__width):
            raise ValueError(
                get_error(f"Exit position {self.__end} is out of bounds")
            )
        elif self.__grid[self.__entry[0]][self.__entry[1]] == -1:
            raise ValueError(
                get_error(f"Entry position {self.__entry} is on the 42")
            )
        elif self.__grid[self.__end[0]][self.__end[1]] == -1:
            raise ValueError(
                get_error(f"Exit position {self.__end} is on the 42")
            )
        elif self.__entry == self.__end:
            raise ValueError(
                get_error(
                    f"Entry position {self.__entry} and exit position "
                    "are the same"
                )
            )

    def __is_dead_end(self, r: int, c: int) -> bool:
        """Return True if the cell has exactly 3 closed walls."""
        value: int = self.__grid[r][c]
        return value != -1 and bin(value).count("1") == 3

    def __is_open_square(self, r: int, c: int) -> bool:
        """Return True if the 3x3 square at (r, c) has no inner wall.

        Args:
            r: Row of the top-left cell.
            c: Column of the top-left cell.
        """
        if r < 0 or c < 0:
            return False
        if r + 2 >= self.__height or c + 2 >= self.__width:
            return False

        for row in range(r, r + 3):
            for col in range(c, c + 3):
                if self.__grid[row][col] == -1:
                    return False

        for row in range(r, r + 3):
            for col in (c, c + 1):
                if self.__grid[row][col] == -1:
                    return False
                if self.__grid[row][col] & 2:
                    return False

        for col in range(c, c + 3):
            for row in (r, r + 1):
                if self.__grid[row][col] == -1:
                    return False
                if self.__grid[row][col] & 4:
                    return False

        return True

    def __is_in_open_square(self, r: int, c: int) -> bool:
        """Return True if the cell belongs to a fully open 3x3 square."""
        for row in range(r - 2, r + 1):
            for col in range(c - 2, c + 1):
                if self.__is_open_square(row, col):
                    return True
        return False

    def braid(self) -> None:
        """Remove dead ends by opening one more wall in each of them.

        Used for PERFECT=False. A wall is opened back if it would create a
        3x3 open area.
        """
        for r in range(self.__height):
            for c in range(self.__width):
                if not self.__is_dead_end(r, c):
                    continue

                dead_neighbors: list[tuple[int, int, int, int]] = []
                other_neighbors: list[tuple[int, int, int, int]] = []

                for dl, dc, bit, bit_opp in MazeGenerator.DIRECTIONS:
                    row: int = r + dl
                    col: int = c + dc
                    if not (
                        0 <= row < self.__height and 0 <= col < self.__width
                    ):
                        continue
                    if self.__grid[row][col] == -1:
                        continue
                    if not (self.__grid[r][c] & bit):
                        continue

                    candidate: tuple[int, int, int, int] = (
                        row, col, bit, bit_opp
                    )
                    if self.__is_dead_end(row, col):
                        dead_neighbors.append(candidate)
                    else:
                        other_neighbors.append(candidate)

                shuffle(dead_neighbors)
                shuffle(other_neighbors)
                candidates: list[tuple[int, int, int, int]] = (
                    dead_neighbors + other_neighbors
                )

                for row, col, bit, bit_opp in candidates:
                    self.__grid[r][c] &= ~bit
                    self.__grid[row][col] &= ~bit_opp

                    if self.__is_in_open_square(
                        r, c
                    ) or self.__is_in_open_square(row, col):
                        self.__grid[r][c] |= bit
                        self.__grid[row][col] |= bit_opp
                    else:
                        break

    def solve(self) -> None:
        """Find the shortest entry-to-exit path (BFS) and store it."""
        ex: int
        ey: int
        end_r: int
        end_c: int
        cr: int
        cc: int
        ex, ey = self.__entry
        end_r, end_c = self.__end
        end: tuple[int, int] = (end_r, end_c)

        queue: deque[tuple[int, int]] = deque([(ex, ey)])
        parent: dict[tuple[int, int], tuple[int, int] | None] = {
            (ex, ey): None
        }

        while queue:
            current: tuple[int, int] = queue.popleft()
            cr, cc = current

            if current == end:
                cell: tuple[int, int] | None = end
                lst: list[list[int]] = []
                while cell is not None:
                    lst.append([cell[0], cell[1]])
                    cell = parent[cell]
                lst.reverse()
                self.__path = lst
                return

            for dl, dc, bit, _ in MazeGenerator.DIRECTIONS:
                row: int = cr + dl
                col: int = cc + dc
                if (
                    0 <= row < self.__height
                    and 0 <= col < self.__width
                    and (self.__grid[cr][cc] & bit) == 0
                    and (row, col) not in parent
                ):
                    parent[(row, col)] = current
                    queue.append((row, col))

    def randomize_seed(self) -> None:
        """Pick a new random seed."""
        self.__seed = randint(0, 2**32 - 1)

    # Public data accessors

    @property
    def grid(self) -> list[list[int]]:
        """Return a copy of the maze grid.

        Each cell is an integer bitmask: N=1, E=2, S=4, W=8.
        """
        return [row.copy() for row in self.__grid]

    @property
    def path(self) -> list[list[int]]:
        """Return a copy of the entry-to-exit path as [row, column]."""
        return [position.copy() for position in self.__path]

    # Getters

    @property
    def get_width(self) -> int:
        """Number of columns."""
        return self.__width

    @property
    def get_height(self) -> int:
        """Number of rows."""
        return self.__height

    @property
    def get_start_pos(self) -> list[int]:
        """Entry position as [row, column]."""
        return self.__entry

    @property
    def get_end_pos(self) -> list[int]:
        """Exit position as [row, column]."""
        return self.__end

    @property
    def get_file(self) -> str:
        """Output file name."""
        return self.__filename

    @property
    def perfect_mode(self) -> bool:
        """True if the maze must be perfect."""
        return self.__perfect

    @property
    def get_motif_coords(self) -> list[tuple[int, int]]:
        """Coordinates (x, y) of the "42" cells (before close_motif)."""
        coords: list[tuple[int, int]] = []
        for y in range(len(self.__grid)):
            for x in range(len(self.__grid[y])):
                if self.__grid[y][x] == -1:
                    coords.append((x, y))
        return coords
