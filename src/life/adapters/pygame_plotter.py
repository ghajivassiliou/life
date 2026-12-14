from collections.abc import Iterable
from typing import NamedTuple

import pygame

from life.core import game

Colour = tuple[int, int, int]


class SquareSpec(NamedTuple):
    x: int
    y: int
    a: int
    visible: bool


class _Canvas:
    __slots__ = ("_background", "_height", "_rect_colour", "_screen", "_width")

    def __init__(
        self,
        width: int,
        height: int,
        background_colour: Colour = (0, 0, 0),
        rect_colour: Colour = (200, 100, 100),
    ):
        self._width = width
        self._height = height
        self._background = background_colour
        self._rect_colour = rect_colour
        self._screen = None

    def make(self):
        self._screen = pygame.display.set_mode((self._width, self._height))
        self._screen.fill(self._background)

    def render(self, model: Iterable[SquareSpec]):
        for spec in model:
            self.draw_square(spec)

    def draw_square(self, square_spec: SquareSpec):
        colour = self._rect_colour if square_spec.visible else self._background
        self._draw_square(square_spec, colour)

    def _draw_square(self, square_spec: SquareSpec, colour: Colour):
        transformed_y = (
            self._height - square_spec.y - square_spec.a
        )  # so that origin is on the bottom left of the screen and
        #  the square coordinates point to the bottom left of the square
        assert self._screen is not None, "Screen cannot be None at this stage"
        pygame.draw.rect(
            self._screen,
            colour,
            [square_spec.x, transformed_y, square_spec.a, square_spec.a],
        )

    def update(self):
        pygame.display.flip()


class Plotter:
    def __init__(self, canvas: _Canvas, grid_spacing: int = 20):
        self._grid_spacing = grid_spacing
        self._canvas = canvas

    def present(self, grid: game.GameState) -> list[SquareSpec]:
        width, height = grid.dimensions
        specs = [
            self._convert_to_spec(x, y, grid)
            for x in range(width)
            for y in range(height)
        ]
        self._canvas.render(specs)
        self._canvas.update()
        return specs

    def _convert_to_spec(self, x, y, grid) -> SquareSpec:
        coordinates = game.Coordinates(x, y)
        alive = coordinates in grid.positive_coordinates
        square_x = coordinates.x * self._grid_spacing
        square_y = coordinates.y * self._grid_spacing
        square_spec = SquareSpec(square_x, square_y, self._grid_spacing, alive)
        return square_spec


class PlotterBuilder:
    def __init__(self):
        self._canvas = None

    def build(self) -> Plotter:
        return Plotter(self.canvas, self._grid_spacing)

    def with_grid_spacing(self, grid_spacing: int):
        self._grid_spacing = grid_spacing

    def with_dimenstions(self, dimensions: tuple[int, int]):
        self._dimensions = dimensions

    def with_canvas(self, canvas: _Canvas):
        self._canvas = canvas

    @property
    def canvas(self) -> _Canvas:
        if self._canvas:
            return self._canvas
        else:
            width = self._dimensions[0] * self._grid_spacing
            height = self._dimensions[1] * self._grid_spacing
            cv = _Canvas(width, height)
            cv.make()
            return cv


if __name__ == "__main__":

    def _hang_until_quit_event():
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

    def _draw_n_squares(n):
        a = 20
        for i in range(n):
            cv.draw_square(SquareSpec(i * a, i * a, a, True))

    total_x = 800
    total_y = 400
    cv = _Canvas(total_x, total_y)
    cv.make()
    _draw_n_squares(n=15)
    cv.update()
    _hang_until_quit_event()
    pygame.quit()
