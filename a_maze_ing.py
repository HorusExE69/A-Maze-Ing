"""Entry point of A-Maze-ing: generate a maze and display it."""

from sys import argv, exit
from time import sleep
from ansi_code import get_error
from maze import generate_maze
from display import TerminalDisplay, MlxDisplay
from typedefs import Point


class UsageError(Exception):
    """Raised when the program is called with bad arguments."""

    def __init__(self) -> None:
        """Build the error with the usage message."""
        super().__init__(
            get_error("Usage: python3 a_maze_ing.py <config_file>")
        )


def load_maze(reset_seed: int) -> tuple[str, Point, Point, list[Point], str]:
    """Generate a maze and return the data needed by MlxDisplay."""
    maze, motif_coords, path_str = generate_maze(argv[1], reset_seed)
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
        tmp_width = 0
        tmp_height = 0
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

    is_path_visible = True
    wall_color = "black"
    motif_color = "red"
    path_color = "blue"

    TerminalDisplay.print_welcome()

    # Generate the maze only once initially
    maze, motif_coords, path_str = generate_maze(argv[1], 0)

    while True:

        # Rebuild the display using the existing maze
        chars = TerminalDisplay.get_chars(
            is_path_visible, wall_color, motif_color, path_color
        )

        sy, sx = maze.get_start_pos
        ey, ex = maze.get_end_pos
        displayer = TerminalDisplay(
            maze.get_file,
            (sx, sy),
            (ex, ey),
            motif_coords,
            path_str,
            chars,
        )
        str_map = displayer.print_map()

        sleep(1)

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
            overrides = TerminalDisplay.ask_custom_config(maze)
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
        exit()

    except (OSError, ValueError) as e:
        TerminalDisplay.print_error(f"Error: {e}")
        exit()

    except (EOFError, KeyboardInterrupt):
        TerminalDisplay.print_interrupt()
        exit()

    except Exception as e:
        TerminalDisplay.print_error(e)
        exit()
