"""Type aliases shared by the maze generator and the displays."""
from typing import TypeAlias

Cell: TypeAlias = dict[str, bool]
Grid: TypeAlias = list[list[str]]
Point: TypeAlias = tuple[int, int]
