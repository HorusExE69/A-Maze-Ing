"""Terminal display of the maze and its menu."""
from sys import stderr
from time import sleep
from ansi_code import get_ansi, get_error
from maze import MazeGenerator
from .display import Display


class TerminalDisplay(Display):
    """Render a maze seed in the terminal (print, input and ANSI colors)."""

    COLORS: list[str] = [
        "black",
        "red",
        "green",
        "yellow",
        "blue",
        "magenta",
        "cyan",
        "white",
        "bright_black",
        "bright_red",
        "bright_green",
        "bright_yellow",
        "bright_blue",
        "bright_magenta",
        "bright_cyan",
        "bright_white"
    ]

    def print_map(self) -> list[str]:
        """Print the maze row by row and return the rows."""
        rowed_map: list[str] = self.get_map()

        for row in rowed_map:
            print(row)
            sleep(3 / max(0.2, len(rowed_map)))

        return (rowed_map)

    @staticmethod
    def get_chars(
        is_path_visible: bool,
        wall_color: str,
        motif_color: str,
        path_color: str
    ) -> dict[str, str]:
        """Build the coloured characters used to draw the maze.

        Args:
            is_path_visible: Whether the solution path is drawn.
            wall_color: ANSI colour of the walls.
            motif_color: ANSI colour of the "42" pattern.
            path_color: ANSI colour of the path.

        Returns:
            The characters, by kind of cell.
        """

        return {
            "BORDER_CHAR": get_ansi("#", wall_color),
            "WALL_CHAR": get_ansi("@", wall_color),
            "SPACE_CHAR": get_ansi(" "),
            "PATH_CHAR": get_ansi("○", path_color) if is_path_visible else " ",
            "MOTIF_CHAR": get_ansi("@", motif_color),
            "START_CHAR": get_ansi("S", "green"),
            "END_CHAR": get_ansi("E", "green")
        }

    @staticmethod
    def display_menu(
        is_path_visible: bool,
        wall_color: str,
        motif_color: str,
        path_color: str
    ) -> None:
        """Print the menu with the current colours.

        Args:
            is_path_visible: Whether the solution path is drawn.
            wall_color: Current wall colour.
            motif_color: Current "42" colour.
            path_color: Current path colour.
        """

        txt: str = get_ansi(
            "\nNow that the maze just displays, "
            "you can choose further options:\n",
            "bold", "underline", "magenta"
        )

        txt += get_ansi(
            "1 - Re-generate a new maze and display it\n",
            "bright_magenta"
        )

        txt += get_ansi(
            "2 - Show/Hide a valid shortest path "
            "from the entrance to the exit\n",
            "bright_magenta"
        )

        txt += get_ansi(
            f"3 - Change maze wall colours (current: {wall_color})\n",
            "bright_magenta"
        )

        txt += get_ansi(
            f"4 - Change the 42 pattern colour (current: {motif_color})\n",
            "bright_magenta"
        )

        txt += get_ansi(
            f"5 - Change the path colour (current: {path_color})\n",
            "bright_magenta"
        )

        txt += get_ansi(
            "6 - Re-generate a maze with a custom configuration\n",
            "bright_magenta"
        )

        txt += get_ansi(
            "7 - Write the maze in a file\n",
            "bright_magenta"
        )

        txt += get_ansi(
            "0 - Stop the program properly\n",
            "bright_magenta"
        )

        print(txt)

    @staticmethod
    def choose_color() -> str:
        """Ask the user to pick a colour until the answer is valid.

        Returns:
            The chosen colour name.
        """
        print(get_ansi("\nAvailable colors:", "bold", "cyan"))

        for index, color in enumerate(TerminalDisplay.COLORS, start=1):
            print(get_ansi(f"{index} - {color}", color))

        while True:
            choice: str = input(
                get_ansi("\nChoose a color: ", "blue")
            ).strip()

            if choice.isdigit():
                index = int(choice) - 1

                if 0 <= index < len(TerminalDisplay.COLORS):
                    return TerminalDisplay.COLORS[index]

            if choice in TerminalDisplay.COLORS:
                return choice

            print(get_error("Invalid color. Try again."))

    @staticmethod
    def ask_custom_config(maze: MazeGenerator) -> dict[str, str]:
        """Ask the user for config values to override.

        Args:
            maze: Current maze, used to show the current values.

        Returns:
            The keys the user filled in, with their new values.
        """
        start: list[int] = maze.get_start_pos
        fields: list[tuple[str, str, str]] = [
            ("WIDTH", "Width", str(maze.get_width)),
            ("HEIGHT", "Height", str(maze.get_height)),
            ("ENTRY", "Entry (x,y)", f"{start[1]},{start[0]}"),
            ("EXIT", "Exit (x,y)", "Width - 1, Height - 1"),
            ("PERFECT", "Perfect (True/False)", str(maze.perfect_mode)),
            ("SEED", "Seed (empty = random)", ""),
        ]

        print(get_ansi("Custom config (empty = keep current value)",
                       "bold", "cyan"))
        overrides: dict[str, str] = {}
        for key, label, current in fields:
            value: str = input(
                get_ansi(f"{label} [{current}]: ", "blue")
            ).strip()
            if value:
                overrides[key] = value
        return overrides

    @staticmethod
    def parse_menu(
        is_path_visible: bool,
        wall_color: str,
        motif_color: str,
        path_color: str
    ) -> tuple[str, bool, str, str, str]:
        """Show the menu and handle the user's choice.

        Args:
            is_path_visible: Whether the solution path is drawn.
            wall_color: Current wall colour.
            motif_color: Current "42" colour.
            path_color: Current path colour.

        Returns:
            The action to perform and the (possibly updated) display options.
        """

        while True:
            TerminalDisplay.display_menu(
                is_path_visible, wall_color, motif_color, path_color
            )

            choice: str = input(
                get_ansi("Which choice have you made?\t\t", "blue")
            ).strip()

            print()

            if choice == "0":
                print(get_ansi(
                    "Thanks for using our program! See you soon!",
                    "green", "bold"
                ))

                return ("quit", is_path_visible,
                        wall_color, motif_color, path_color)

            elif choice == "1":
                return ("regenerate", is_path_visible,
                        wall_color, motif_color, path_color)

            elif choice == "2":
                is_path_visible = not is_path_visible

                print(get_ansi(
                    f"The path is now "
                    f"{'visible' if is_path_visible else 'invisible'}",
                    "green", "bold"
                ))

                return ("redraw", is_path_visible,
                        wall_color, motif_color, path_color)

            elif choice == "3":
                wall_color = TerminalDisplay.choose_color()

                print(get_ansi(
                    f"Wall color changed to {wall_color}",
                    "green", "bold"
                ))

                return ("redraw", is_path_visible,
                        wall_color, motif_color, path_color)

            elif choice == "4":
                motif_color = TerminalDisplay.choose_color()

                print(get_ansi(
                    f"42 pattern color changed to {motif_color}",
                    "green", "bold"
                ))

                return ("redraw", is_path_visible,
                        wall_color, motif_color, path_color)

            elif choice == "5":
                path_color = TerminalDisplay.choose_color()

                print(get_ansi(
                    f"Path color changed to {path_color}",
                    "green", "bold"
                ))

                return ("redraw", is_path_visible,
                        wall_color, motif_color, path_color)

            elif choice == "6":
                return ("custom", is_path_visible,
                        wall_color, motif_color, path_color)

            elif choice == "7":
                return ("write", is_path_visible,
                        wall_color, motif_color, path_color)

            else:
                print(get_error(
                    "Invalid choice. Please choose between 0 and 7."
                ))

    @staticmethod
    def print_rerun() -> None:
        """Tell the user that a new maze is being generated."""
        print(get_ansi("The program will rerun", "green", "bold"), end="")

        for _ in range(3):
            print(get_ansi(".", "green", "bold"), end="")

        print()

    @staticmethod
    def clean(str_map: list[str]) -> str:
        """Remove the ANSI codes from a displayed map.

        Args:
            str_map: Rows of the map, with ANSI codes.

        Returns:
            The plain-text map, one row per line.
        """
        clean_map: list[str] = []
        for row in str_map:
            clean_row: str = ""
            splitted_row: list[str] = row.split(get_ansi(""))
            for char in splitted_row:
                if "@" in char:
                    clean_row += "@"
                if "#" in char:
                    clean_row += "#"
                if "○" in char:
                    clean_row += "○"
                if " " in char:
                    clean_row += " "
                if "S" in char:
                    clean_row += "S"
                if "E" in char:
                    clean_row += "E"
            clean_map.append(clean_row)
        return '\n'.join(clean_map)

    @staticmethod
    def print_welcome() -> None:
        """Print the welcome message."""
        print(get_ansi(
            "Welcome to our Amazing A-Maze-Ing!\n",
            "bold", "green"
        ))

    @staticmethod
    def ask_filename() -> str:
        """Ask the name of the file to write the maze into.

        Returns:
            The file name typed by the user.
        """
        return input(get_ansi(
            "In which file do you want to write the maze? ",
            "blue"))

    @staticmethod
    def print_error(error: str | Exception) -> None:
        """Print an error message in red on stderr."""
        print(get_error(error), file=stderr)

    @staticmethod
    def print_interrupt() -> None:
        """Tell the user the program was stopped (Ctrl+C)."""
        print(get_error("\n\nUser manually stopped the program."))
