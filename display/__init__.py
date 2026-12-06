"""Maze displays: terminal (ANSI) and MiniLibX window."""
from .display import Display
from .terminal_display import TerminalDisplay
from .mlx_display import MlxDisplay

__all__: list[str] = ["Display", "TerminalDisplay", "MlxDisplay"]
