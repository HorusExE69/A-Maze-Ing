"""Entry point of A-Maze-ing: generate a maze and display it."""

from sys import argv, exit
from time import sleep
from ansi_code import get_error
from maze import generate_maze
from display import TerminalDisplay, MlxDisplay
from typedefs import Point
from maze import MazeGenerator


class UsageError(Exception):
    """Raised when the program is called with bad arguments."""

    def __init__(self) -> None:
        """Build the error with the usage message."""
        super().__init__(
            get_error("Usage: python3 a_maze_ing.py <config_file>")
        )


def load_maze(reset_seed: int) -> tuple[str, Point, Point, list[Point], str]:
    """Generate a maze and return the data needed by MlxDisplay."""
    maze: MazeGenerator
    motif_coords: list[Point]
    path_str: str
    maze, motif_coords, path_str = generate_maze(argv[1], reset_seed)
    sx: int
    sy: int
    ex: int
    ey: int
    sy, sx = maze.get_start_pos
    ey, ex = maze.get_end_pos
    return maze.get_file, (sx, sy), (ex, ey), motif_coords, path_str


def main() -> None:
    """Parse the arguments, generate the maze and run a display.

    Raises:
        UsageError: If the number of arguments is wrong.
    """
    if len(argv) != 2:
        raise UsageError()

    with open(argv[1], "r") as config_file:
        tmp_width: int = 0
        tmp_height: int = 0
        key: str
        value: str
        for line in config_file:
            line = line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)

            key = key.strip()
            value = value.strip()

            if key == "WIDTH":
                tmp_width = int(value)
            if key == "HEIGHT":
                tmp_height = int(value)

            if key == "DISPLAY" and value.lower() == "mlx":
                filename: str
                start: Point
                end: Point
                motif_coords: list[Point]
                path_str: str
                filename, start, end, motif_coords, path_str = load_maze(0)

                if tmp_width > 400 or tmp_height > 400:
                    raise ValueError("Maze size is too high for"
                                     " a good display.")

                MlxDisplay(
                    filename,
                    start,
                    end,
                    motif_coords,
                    path_str,
                    {},
                    regenerate=lambda: load_maze(1),
                ).run()
                print(get_error("The program stopped."))
                return
            if key == "DISPLAY" and value.lower() != "term":
                print(get_error(f"Invalid value for DISPLAY: '{value}'. "
                                "Displaying in terminal by default."))

    is_path_visible: bool = True
    wall_color: str = "black"
    motif_color: str = "red"
    path_color: str = "blue"

    TerminalDisplay.print_welcome()

    # Generate the maze only once initially
    maze: MazeGenerator
    maze, motif_coords, path_str = generate_maze(argv[1], 0)

    while True:

        # Rebuild the display using the existing maze
        chars: dict[str, str] = TerminalDisplay.get_chars(
            is_path_visible, wall_color, motif_color, path_color
        )

        sx: int
        sy: int
        ex: int
        ey: int
        sy, sx = maze.get_start_pos
        ey, ex = maze.get_end_pos
        displayer: TerminalDisplay = TerminalDisplay(
            maze.get_file,
            (sx, sy),
            (ex, ey),
            motif_coords,
            path_str,
            chars,
        )
        str_map: list[str] = displayer.print_map()

        sleep(1)

        action: str
        action, is_path_visible, wall_color, motif_color, path_color = (
            TerminalDisplay.parse_menu(
                is_path_visible, wall_color, motif_color, path_color
            )
        )

        if action == "quit":
            break

        elif action == "regenerate":
            TerminalDisplay.print_rerun()

            maze, motif_coords, path_str = generate_maze(argv[1], 1)

        elif action == "write":
            filename = TerminalDisplay.ask_filename()

            with open(filename, "w") as f:
                f.write(TerminalDisplay.clean(str_map))

        elif action == "custom":
            overrides: dict[str, str] = TerminalDisplay.ask_custom_config(maze)
            try:
                maze, motif_coords, path_str = generate_maze(
                    argv[1], 1, overrides
                )
                TerminalDisplay.print_rerun()
            except (OSError, ValueError) as e:
                TerminalDisplay.print_error(f"Error: {e}")


if __name__ == "__main__":
    try:
        main()

    except UsageError as e:
        TerminalDisplay.print_error(e)
        exit(1)

    except (OSError, ValueError) as e:
        TerminalDisplay.print_error(f"Error: {e}")
        exit(1)

    except (EOFError, KeyboardInterrupt):
        TerminalDisplay.print_interrupt()
        exit()

    except Exception as e:
        TerminalDisplay.print_error(e)
        exit(1)
