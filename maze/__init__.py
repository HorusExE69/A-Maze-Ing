"""Reusable maze generation package."""
from .MazeGenerator import MazeGenerator
from .generation import generate_maze

__all__: list[str] = ["MazeGenerator", "generate_maze"]
