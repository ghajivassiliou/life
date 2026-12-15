from collections.abc import Iterable
from typing import NamedTuple, Protocol

import pygame

from life.core import game

Colour = tuple[int, int, int]


class SquareSpec(NamedTuple):
    x: int
    y: int
    a: int
    visible: bool


class View(Protocol):
    def render(self, model: Iterable[SquareSpec]) -> None: ...


class _PygameView:
    __slots__ = ("_background", "_height", "_rect_colour", "_screen", "_width")

    def __init__(
        self,
        screen: pygame.Surface,
        height: int,
        background_colour: Colour = (0, 0, 0),
        rect_colour: Colour = (200, 100, 100),
    ):
        self._screen = screen
        self._height = height
        self._background = background_colour
        self._rect_colour = rect_colour

    def render(self, model: Iterable[SquareSpec]):
        for spec in model:
            self._draw_square(spec)
        pygame.display.flip()

    def _draw_square(self, square_spec: SquareSpec):
        colour = self._rect_colour if square_spec.visible else self._background
        transformed_y = (
            self._height - square_spec.y - square_spec.a
        )  # so that origin is on the bottom left of the screen and
        #  the square coordinates point to the bottom left of the square
        pygame.draw.rect(
            self._screen,
            colour,
            [square_spec.x, transformed_y, square_spec.a, square_spec.a],
        )


class Presenter:
    def __init__(self, view: View, grid_spacing: int = 20):
        self._grid_spacing = grid_spacing
        self._view = view

    def present(self, grid: game.GameState) -> list[SquareSpec]:
        width, height = grid.dimensions
        specs = [
            self._convert_to_spec(x, y, grid)
            for x in range(width)
            for y in range(height)
        ]
        self._view.render(specs)
        return specs

    def _convert_to_spec(self, x: int, y: int, grid: game.GameState) -> SquareSpec:
        coordinates = game.Coordinates(x, y)
        alive = coordinates in grid.positive_coordinates
        square_x = coordinates.x * self._grid_spacing
        square_y = coordinates.y * self._grid_spacing
        square_spec = SquareSpec(square_x, square_y, self._grid_spacing, alive)
        return square_spec


class PresenterBuilder:
    def __init__(self):
        self._view = None

    def build(self) -> Presenter:
        return Presenter(self.view, self._grid_spacing)

    def with_grid_spacing(self, grid_spacing: int):
        self._grid_spacing = grid_spacing

    def with_dimenstions(self, dimensions: tuple[int, int]):
        self._dimensions = dimensions

    def with_view(self, view: View):
        self._view = view

    @property
    def view(self) -> View:
        if self._view:
            return self._view
        else:
            width = self._dimensions[0] * self._grid_spacing
            height = self._dimensions[1] * self._grid_spacing
            screen = pygame.display.set_mode((width, height))
            cv = _PygameView(screen, height)
            return cv


if __name__ == "__main__":

    def _hang_until_quit_event():
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

    def _build_specs(n):
        a = 20
        specs = [SquareSpec(i * a, i * a, a, True) for i in range(n)]
        return specs

    total_x = 800
    total_y = 400
    specs = _build_specs(n=15)
    screen = pygame.display.set_mode((total_x, total_y))
    cv = _PygameView(screen, total_y)
    cv.render(specs)

    _hang_until_quit_event()
    pygame.quit()
