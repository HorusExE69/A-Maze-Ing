"""ANSI escape codes used to colour the terminal output."""
ANSI_CODE: dict[str, str] = {
    # Reset
    "reset": "\033[0m",

    # Styles
    "bold": "\033[1m",
    "dim": "\033[2m",
    "italic": "\033[3m",
    "underline": "\033[4m",
    "blink": "\033[5m",
    "reverse": "\033[7m",
    "hidden": "\033[8m",
    "strikethrough": "\033[9m",

    # Foreground colors
    "black": "\033[30m",
    "red": "\033[31m",
    "green": "\033[32m",
    "yellow": "\033[33m",
    "blue": "\033[34m",
    "magenta": "\033[35m",
    "cyan": "\033[36m",
    "white": "\033[37m",

    # Bright foreground colors
    "bright_black": "\033[90m",
    "bright_red": "\033[91m",
    "bright_green": "\033[92m",
    "bright_yellow": "\033[93m",
    "bright_blue": "\033[94m",
    "bright_magenta": "\033[95m",
    "bright_cyan": "\033[96m",
    "bright_white": "\033[97m",

    # Background colors
    "bg_black": "\033[40m",
    "bg_red": "\033[41m",
    "bg_green": "\033[42m",
    "bg_yellow": "\033[43m",
    "bg_blue": "\033[44m",
    "bg_magenta": "\033[45m",
    "bg_cyan": "\033[46m",
    "bg_white": "\033[47m",

    # Bright background colors
    "bg_bright_black": "\033[100m",
    "bg_bright_red": "\033[101m",
    "bg_bright_green": "\033[102m",
    "bg_bright_yellow": "\033[103m",
    "bg_bright_blue": "\033[104m",
    "bg_bright_magenta": "\033[105m",
    "bg_bright_cyan": "\033[106m",
    "bg_bright_white": "\033[107m",
}


def get_ansi(txt: str | Exception, *args: str) -> str:
    """Wrap a text in ANSI codes, followed by a reset code.

    Args:
        txt: Text (or exception) to colour.
        *args: Names of ANSI_CODE entries (colours, styles).

    Returns:
        The coloured text.

    Raises:
        ValueError: If a code name is not a str or is unknown.
    """
    if not all([type(arg) is str for arg in args]):
        raise (ValueError(get_error("All values should be str")))
    if not all([arg in list(ANSI_CODE.keys()) for arg in args]):
        raise (ValueError(get_error("All values should be in ANSI_CODE")))
    return (f"{''.join(ANSI_CODE[arg] for arg in args)}"
            f"{txt}{ANSI_CODE['reset']}")


def get_error(txt: str | Exception) -> str:
    """Return the text in bold red, for error messages."""
    return get_ansi(txt, "red", "bold")
