"""MiniLibX (graphical window) display of the maze."""
from typing import Callable
from mlx_utils import Key
from typedefs import Point
from .display import Display
from time import monotonic
from ansi_code import get_error
try:
    from mlx import Mlx
except ImportError as e:
    print(get_error(f"Error: {e}.\nTry `make install`."))
    exit()


class MlxDisplay(Display):
    """
    Render a maze seed in a MiniLibX window.

    Attributes:
        mlx: MiniLibX binding.
        mlx_ptr: MiniLibX connection pointer.
        win: Window pointer.
        win_width: Window width in pixels.
        win_height: Window height in pixels.
    """

    BACKGROUND: int = 0xFF14141C
    WALL_COLORS: list[int] = [
        0xFFF5F5F5, 0xFFE8B04B, 0xFF4BC0E8, 0xFFE84B8A, 0xFF7CE84B
    ]
    MOTIF_COLORS: list[int] = [0xFFE84B4B, 0xFF9B6BFF, 0xFFE8B04B, 0xFF4BC0E8]
    PATH_COLOR: int = 0xFF3B82F6
    START_COLOR: int = 0xFF22C55E
    END_COLOR: int = 0xFFEF4444
    TEXT_COLOR: int = 0xFFD0D0D0

    MARGIN: int = 20
    MENU_HEIGHT: int = 50

    MIN_REDRAW_DELAY: float = 0.1

    def __init__(
        self,
        filename: str,
        start: Point | list[int],
        end: Point | list[int],
        motif_coords: list[Point],
        path: str,
        chars: dict[str, str],
        title: str = "A-Maze-Ing",
        regenerate: Callable[[], tuple[str, Point,
                                       Point, list[Point], str]] | None = None
    ) -> None:
        """Open the MiniLibX connection and the window.

        Args:
            filename: Maze file written by the generator.
            start: Entry coordinates (x, y).
            end: Exit coordinates (x, y).
            motif_coords: Coordinates (x, y) of the "42" cells.
            path: Shortest path as N/E/S/W letters.
            chars: Unused here (needed by the base class).
            title: Window title.
            regenerate: Function returning the data of a new maze (R key).

        Raises:
            ValueError: If MiniLibX or the window cannot be created.
        """
        super().__init__(filename, start, end, motif_coords, path, chars)
        self.title: str = title
        self.mlx: Mlx = Mlx()
        self.mlx_ptr: int | None = self.mlx.mlx_init()
        if not self.mlx_ptr:
            raise ValueError("Unable to initialize MiniLibX")
        ret: int
        screen_w: int
        screen_h: int
        ret, screen_w, screen_h = self.mlx.mlx_get_screen_size(self.mlx_ptr)
        if ret != 0:
            raise ValueError("Unable to read the screen size")
        self.win_width: int = int(screen_w * 0.8)
        self.win_height: int = int(screen_h * 0.8)
        self.win: int | None = self.mlx.mlx_new_window(
            self.mlx_ptr, self.win_width, self.win_height, self.title
        )
        if not self.win:
            raise ValueError("Unable to create the window")

        # 33 = ClientMessage (window close button)
        self.mlx.mlx_hook(self.win, 33, 0, self.close, None)

        self.regenerate: Callable[
            [], tuple[str, Point, Point, list[Point], str]
        ] | None = regenerate
        self.show_path: bool = True
        self.wall_index: int = 0
        self.motif_index: int = 0

        self.img: int | None = None
        self.data: memoryview = memoryview(b"")
        self.size_line: int = 0
        self.img_width: int = 0
        self.img_height: int = 0
        self.cell: int = 0
        self.wall: int = 0

        self.dirty: bool = False
        self.last_draw: float = 0.0

        self.menu_pending: bool = True

    def load(self) -> None:
        """Read the maze file, then compute the cell size and the image."""
        self.parse_file()
        self.validate_hints()
        self.validate_point(self.start)
        self.validate_point(self.end)

        cols: int = len(self.hints[0])
        rows: int = len(self.hints)
        usable_w: int = self.win_width - 2 * self.MARGIN
        usable_h: int = self.win_height - 2 * self.MARGIN - self.MENU_HEIGHT
        self.cell = max(4, min(usable_w // cols, usable_h // rows))
        self.wall = max(1, self.cell // 8)

        width: int = cols * self.cell + self.wall
        height: int = rows * self.cell + self.wall
        if self.img is None or (width, height) != (self.img_width,
                                                   self.img_height):
            if self.img is not None:
                self.mlx.mlx_destroy_image(self.mlx_ptr, self.img)
            self.img = self.mlx.mlx_new_image(self.mlx_ptr, width, height)
            if not self.img:
                raise ValueError("Unable to create the image")
            self.img_width, self.img_height = width, height
            self.data, _, self.size_line, _ = self.mlx.mlx_get_data_addr(
                self.img
            )

    def fill_rect(self, x: int, y: int, w: int, h: int, color: int) -> None:
        """Paint a rectangle of the image (clipped to the image)."""
        x0: int = max(0, x)
        y0: int = max(0, y)
        x1: int = min(self.img_width, x + w)
        y1: int = min(self.img_height, y + h)
        if x0 >= x1 or y0 >= y1:
            return
        row: bytes = color.to_bytes(4, "little") * (x1 - x0)
        for line in range(y0, y1):
            start: int = line * self.size_line + x0 * 4
            self.data[start:start + len(row)] = row

    def fill_cell(self, x: int, y: int, color: int, inset: int = 0) -> None:
        """Paint the inside of a maze cell, `inset` pixels from its walls."""
        pad: int = self.wall + inset
        size: int = self.cell - self.wall - 2 * inset
        self.fill_rect(x * self.cell + pad, y * self.cell + pad,
                       size, size, color)

    def center(self, x: int, y: int) -> Point:
        """Pixel coordinates of the center of a maze cell."""
        half: int = (self.cell + self.wall) // 2
        return x * self.cell + half, y * self.cell + half

    def draw_walls(self) -> None:
        """Draw every closed wall of every cell."""
        color: int = self.WALL_COLORS[self.wall_index]
        c: int = self.cell
        t: int = self.wall
        for y, row in enumerate(self.hints):
            for x, hint in enumerate(row):
                px: int = x * c
                py: int = y * c
                if hint["north"]:
                    self.fill_rect(px, py, c + t, t, color)
                if hint["south"]:
                    self.fill_rect(px, py + c, c + t, t, color)
                if hint["west"]:
                    self.fill_rect(px, py, t, c + t, color)
                if hint["east"]:
                    self.fill_rect(px + c, py, t, c + t, color)

    def draw_solution(self) -> None:
        """Draw the shortest path as a thick line between cell centers."""
        moves: dict[str, Point] = {
            "N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)
        }
        thick: int = max(2, self.cell // 4)
        x: int
        y: int
        dx: int
        dy: int
        ax: int
        ay: int
        bx: int
        by: int
        left: int
        top: int
        x, y = self.start
        for letters in self.path:
            dx, dy = moves[letters]
            ax, ay = self.center(x, y)
            x, y = x + dx, y + dy
            bx, by = self.center(x, y)
            left, top = min(ax, bx) - thick // 2, min(ay, by) - thick // 2
            self.fill_rect(left, top, abs(bx - ax) + thick,
                           abs(by - ay) + thick, self.PATH_COLOR)

    def draw(self) -> None:
        """Draw the whole maze into the image."""
        self.fill_rect(0, 0, self.img_width, self.img_height,
                       self.BACKGROUND)
        motif_color: int = self.MOTIF_COLORS[self.motif_index]
        for x, y in self.motif_coords:
            self.fill_cell(x, y, motif_color)
        if self.show_path:
            self.draw_solution()
        inset: int = max(1, self.cell // 6)
        sx: int
        sy: int
        ex: int
        ey: int
        (sx, sy), (ex, ey) = self.start, self.end
        self.fill_cell(sx, sy, self.START_COLOR, inset)
        self.fill_cell(ex, ey, self.END_COLOR, inset)
        self.draw_walls()

    def show_menu(self) -> None:
        """Write the key help line under the maze (once the image is shown)."""
        off_x: int = (self.win_width - self.img_width) // 2
        off_y: int = self.MARGIN
        text_y: int = off_y + self.img_height + 20
        self.mlx.mlx_string_put(
            self.mlx_ptr, self.win, off_x, text_y, self.TEXT_COLOR,
            "[R] Regenerate [P] Show/Hide path [C] Wall colour "
            "[M] 42 Colour [Q] Quit"
        )

    def show(self) -> None:
        """Put the image and the menu text in the window."""
        if self.img is None:
            return
        off_x: int = (self.win_width - self.img_width) // 2
        off_y: int = self.MARGIN
        self.mlx.mlx_put_image_to_window(
            self.mlx_ptr, self.win, self.img, off_x, off_y
        )

    def refresh(self) -> None:
        """Redraw the image and show it."""
        self.draw()
        self.show()

    def on_key(self, keycode: int, param: object) -> None:
        """Handle a key press."""
        if keycode in (Key.Escape, Key.q_key):
            self.close()
            return
        if keycode == Key.r_key and self.regenerate is not None:
            (self.filename, self.start, self.end,
             self.motif_coords, self.path) = self.regenerate()
            self.load()
        elif keycode == Key.p_key:
            self.show_path = not self.show_path
        elif keycode == Key.c_key:
            self.wall_index = (self.wall_index + 1) % len(self.WALL_COLORS)
        elif keycode == Key.m_key:
            self.motif_index = (
                (self.motif_index + 1) % len(self.MOTIF_COLORS)
            )
        else:
            return
        self.dirty = True

    def on_expose(self, param: object) -> None:
        """Put the image back when the window has been hidden."""
        self.show()
        self.menu_pending = True

    def on_loop(self, param: object) -> None:
        """Redraw if something changed, at most every MIN_REDRAW_DELAY."""
        elapsed: float = monotonic() - self.last_draw
        if self.dirty and elapsed >= self.MIN_REDRAW_DELAY:
            self.dirty = False
            self.last_draw = monotonic()
            self.refresh()
        if (self.menu_pending and monotonic() -
                self.last_draw >= self.MIN_REDRAW_DELAY):
            self.menu_pending = False
            self.show_menu()

    def close(self, param: object = None) -> None:
        """Leave the MiniLibX loop (window close button)."""
        self.mlx.mlx_loop_exit(self.mlx_ptr)

    def run(self) -> None:
        """Draw the maze, start the MiniLibX loop, then free the resources."""
        self.load()
        self.refresh()
        self.last_draw = monotonic()
        self.mlx.mlx_key_hook(self.win, self.on_key, None)
        self.mlx.mlx_expose_hook(self.win, self.on_expose, None)
        self.mlx.mlx_loop_hook(self.mlx_ptr, self.on_loop, None)
        self.mlx.mlx_loop(self.mlx_ptr)
        if self.img is not None:
            self.mlx.mlx_destroy_image(self.mlx_ptr, self.img)
        self.mlx.mlx_destroy_window(self.mlx_ptr, self.win)
        self.mlx.mlx_release(self.mlx_ptr)
