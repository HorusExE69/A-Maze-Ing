"""Base display: read, validate and lay out a maze file."""
from ansi_code import get_error
from typedefs import Cell, Grid, Point
from .constants import (
    WALL_BITS, OFFSETS, OPPOSITE, AROUND, NEIGHBORS, to_grid
)


class Display:
    """
    Base class of the maze displays: reads and validates a maze seed.

    Attributes:
        filename: Seed filename.
        start: Start coordinates.
        end: End coordinates.
        motif_coords: Motif coordinates.
        hints: Parsed seed.
        grid: Display grid.
        path: Maze solution path.
        chars: Characters used to draw the maze.
    """

    def __init__(
        self,
        filename: str,
        start: Point | list[int],
        end: Point | list[int],
        motif_coords: list[Point],
        path: str,
        chars: dict[str, str]
    ) -> None:
        """Store the maze data; the file is read later.

        Args:
            filename: Maze file written by the generator.
            start: Entry coordinates (x, y).
            end: Exit coordinates (x, y).
            motif_coords: Coordinates (x, y) of the "42" cells.
            path: Shortest path as N/E/S/W letters.
            chars: Characters used to draw each kind of cell.
        """
        self.filename: str = filename
        self.start: Point | list[int] = start
        self.end: Point | list[int] = end
        self.motif_coords: list[Point] = motif_coords
        self.hints: list[list[Cell]] = []
        self.grid: Grid = []
        self.path: str = path
        self.chars: dict[str, str] = chars

    @property
    def width(self) -> int:
        """Width of the displayed grid."""
        if not self.hints:
            raise ValueError(get_error("Hints are empty"))

        return len(self.hints[0]) * 2 + 1

    @property
    def height(self) -> int:
        """Height of the displayed grid."""
        if not self.hints:
            raise ValueError(get_error("Hints are empty"))

        return len(self.hints) * 2 + 1

    @staticmethod
    def parse_hex(nb: str) -> Cell:
        """Convert a hexadecimal character into wall directions."""
        value: int = int(nb, 16)

        if not 0 <= value <= 15:
            raise ValueError(get_error(f"Invalid hexadecimal value: {nb}"))

        return {name: bool(value & bit) for name, bit in WALL_BITS.items()}

    def parse_file(self) -> None:
        """Read and parse the seed file."""
        self.hints = []

        with open(self.filename, "r") as f:
            for line_number, line in enumerate(f, start=1):
                if line.startswith("\n"):
                    break
                line = line.split("#", 1)[0].strip()

                if not line:
                    continue

                try:
                    row: list[Cell] = [self.parse_hex(c) for c in line]
                except ValueError as error:
                    raise ValueError(
                        get_error(f"Invalid seed at line {line_number}"
                                  f": {error}")
                    ) from error

                if self.hints and len(row) != len(self.hints[0]):
                    raise ValueError(get_error("Inconsistent row width at line"
                                               f"{line_number}"))

                self.hints.append(row)

        if not self.hints:
            raise ValueError(get_error("The seed file is empty"))

    def validate_hints(self) -> None:
        """Check consistency between neighboring cells."""
        height: int = len(self.hints)
        width: int = len(self.hints[0])

        for y, row in enumerate(self.hints):
            for x, hint in enumerate(row):
                for direction, (dx, dy) in OFFSETS.items():
                    nx: int = x + dx
                    ny: int = y + dy

                    if not (0 <= nx < width and 0 <= ny < height):
                        continue

                    opposite: str = OPPOSITE[direction]

                    if hint[direction] != self.hints[ny][nx][opposite]:
                        raise ValueError(
                            get_error(f"Inconsistent walls between "
                                      f"({x}, {y}) and ({nx}, {ny}): "
                                      f"{direction} != {opposite}")
                        )

    def validate_point(self, point: Point | list[int]) -> None:
        """Check whether a point belongs to the maze."""
        x: int
        y: int
        x, y = point

        if not (0 <= y < len(self.hints) and 0 <= x < len(self.hints[y])):
            raise ValueError(get_error(f"Invalid point: {point}"))

    def is_surrounded_by_walls(self, x: int, y: int) -> bool:
        """Check if a cell is surrounded by walls."""
        for dx, dy in NEIGHBORS:
            nx: int = x + dx
            ny: int = y + dy

            if not (0 <= ny < len(self.grid) and 0 <= nx < len(self.grid[ny])):
                return False

            if self.grid[ny][nx] != self.chars["WALL_CHAR"]:
                return False

        return True

    def init_displayed_map(self) -> None:
        """Initialize the display grid and place start/end."""
        width: int = self.width
        height: int = self.height

        self.grid = [
            [self.chars["BORDER_CHAR"]] * width
            if y in (0, height - 1)
            else [self.chars["BORDER_CHAR"]] +
                 [self.chars["SPACE_CHAR"]] * (width - 2) +
                 [self.chars["BORDER_CHAR"]]
            for y in range(height)
        ]

        self.validate_point(self.start)
        self.validate_point(self.end)

        sx: int
        sy: int
        ex: int
        ey: int
        sx, sy = to_grid(*self.start)
        ex, ey = to_grid(*self.end)

        self.grid[sy][sx] = self.chars["START_CHAR"]
        self.grid[ey][ex] = self.chars["END_CHAR"]

    def fill_map(self) -> None:
        """Fill the grid with the parsed seed."""
        cx: int
        cy: int
        for y, row in enumerate(self.hints):
            for x, hint in enumerate(row):
                cx, cy = to_grid(x, y)

                # Sides
                for name, (dx, dy) in OFFSETS.items():
                    if hint[name]:
                        self.grid[cy + dy][cx + dx] = self.chars["WALL_CHAR"]

        for y in range(0, self.height, 2):
            for x in range(0, self.width, 2):
                for dx, dy in OFFSETS.values():
                    if not (0 <= y + dy < self.height and
                            0 <= x + dx < self.width):
                        continue
                    if self.grid[y + dy][x + dx] == self.chars["WALL_CHAR"]:
                        self.grid[y][x] = self.chars["WALL_CHAR"]
                        break

    def draw_path(self) -> None:
        """Draw the maze solution."""
        x: int
        y: int
        new_x: int
        new_y: int
        x, y = self.start
        new_x, new_y = to_grid(x, y)
        for char in self.path:
            for i in range(2):
                if char == 'S':
                    new_y += 1
                if char == 'N':
                    new_y -= 1
                if char == 'E':
                    new_x += 1
                if char == 'W':
                    new_x -= 1
                if self.grid[new_y][new_x] != self.chars["END_CHAR"]:
                    self.grid[new_y][new_x] = self.chars["PATH_CHAR"]

    def draw_motif(self) -> None:
        """Paint motif's walls in red."""
        for x, y in self.motif_coords:
            self.validate_point((x, y))

            cx: int
            cy: int
            cx, cy = to_grid(x, y)

            for dx, dy in AROUND:
                nx: int = cx + dx
                ny: int = cy + dy

                if not (0 <= ny < len(self.grid) and
                        0 <= nx < len(self.grid[ny])):
                    continue

                if self.grid[ny][nx] in (
                    self.chars["BORDER_CHAR"],
                    self.chars["START_CHAR"],
                    self.chars["END_CHAR"],
                ):
                    continue

                self.grid[ny][nx] = self.chars["MOTIF_CHAR"]

    def get_map(self) -> list[str]:
        """Parse the seed, format and display the maze."""
        self.parse_file()
        self.validate_hints()
        self.init_displayed_map()
        self.fill_map()
        self.draw_motif()
        self.draw_path()

        return ["".join(row) for row in self.grid]
