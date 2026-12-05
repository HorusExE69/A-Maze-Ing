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
    if len(argv) not in (2, 3):
        raise UsageError()

    if len(argv) == 3 and argv[2] == "mlx":
        filename, start, end, motif_coords, path_str = load_maze(0)
        MlxDisplay(
            filename,
            start,
            end,
            motif_coords,
            path_str,
            {},
            regenerate=lambda: load_maze(1),
        ).run()
        return

    with open(argv[1], "r") as config_file:
        for line in config_file:
            line = line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)

            key = key.strip()
            value = value.strip()

            if key == "DISPLAY" and value.lower() == "mlx":
                filename, start, end, motif_coords, path_str = load_maze(0)

                MlxDisplay(
                    filename,
                    start,
                    end,
                    motif_coords,
                    path_str,
                    {},
                    regenerate=lambda: load_maze(1),
                ).run()
                return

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

        displayer = TerminalDisplay(
            maze.get_file,
            maze.get_start_pos,
            maze.get_end_pos,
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
        exit(1)

    except (OSError, ValueError) as e:
        TerminalDisplay.print_error(f"Error: {e}")
        exit(1)

    except KeyboardInterrupt:
        TerminalDisplay.print_interrupt()

    except Exception as e:
        TerminalDisplay.print_error(e)
        exit(1)
