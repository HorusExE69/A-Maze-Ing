from sys import argv, exit
from time import sleep
from ansi_code import get_error
from maze import generate_maze
from display import TerminalDisplay


class UsageError(Exception):
    def __init__(self) -> None:
        super().__init__(
            get_error("Usage: python3 a_maze_ing.py <config_file>")
        )


def main() -> None:
    if len(argv) not in (2, 3):
        raise UsageError()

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
            is_path_visible,
            wall_color,
            motif_color,
            path_color
        )

        displayer = TerminalDisplay(
            maze.get_file,
            maze.get_start_pos,
            maze.get_end_pos,
            motif_coords,
            path_str,
            chars
        )
        str_map = displayer.print_map()

        sleep(1)

        (action, is_path_visible,
         wall_color, motif_color, path_color) = TerminalDisplay.parse_menu(
            is_path_visible,
            wall_color,
            motif_color,
            path_color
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
