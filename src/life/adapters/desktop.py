import dataclasses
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


class CoordinateTranformer:
    """
    Tranforms a square's coordinates between world space
    (cartesian) to screen space.
    """

    def __init__(self, height: int):
        self._height = height

    def to_screen(self, x, y, a) -> tuple[int, int]:
        transformed_y = (
            self._height - y - a
        )  # so that origin is on the bottom left of the screen and
        #  the square coordinates point to the bottom left of the square
        return x, transformed_y

    def to_world(self, x, y, a) -> tuple[int, int]:
        transformed_y = self._height - y - a
        return x, transformed_y


class _PygameView:
    def __init__(
        self,
        screen: pygame.Surface,
        coordinate_transformer: CoordinateTranformer,
        background_colour: Colour = (0, 0, 0),
        rect_colour: Colour = (200, 100, 100),
    ):
        self._screen = screen
        self._coordinate_transformer = coordinate_transformer
        self._background = background_colour
        self._rect_colour = rect_colour

    def render(self, model: Iterable[SquareSpec]):
        for spec in model:
            self._draw_square(spec)
        pygame.display.flip()

    def _draw_square(self, square_spec: SquareSpec):
        colour = self._rect_colour if square_spec.visible else self._background
        x, y = self._coordinate_transformer.to_screen(
            square_spec.x, square_spec.y, square_spec.a
        )
        pygame.draw.rect(
            self._screen,
            colour,
            [x, y, square_spec.a, square_spec.a],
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
            transformer = CoordinateTranformer(height)
            cv = _PygameView(screen, transformer)
            return cv


@dataclasses.dataclass(frozen=True, slots=True)
class Click:
    x: int  # screen pixels, as pygame reports them
    y: int


InputEvent = Click


class EventSource(Protocol):
    def events(self) -> Iterable[InputEvent]: ...


class PygameEventSource:
    """Left clicks from the pygame window, until the window is closed."""

    def events(self) -> Iterable[InputEvent]:
        while True:
            event = pygame.event.wait()
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                yield Click(*event.pos)


class ClickHandler:
    def __init__(self, transformer: CoordinateTranformer, square_side):
        self._transformer = transformer
        self._square_side = square_side

    def handle(self, click: Click) -> game.ToggleCell:
        x, y = self._transformer.to_world(click.x, click.y, 1)
        x_coordinate = x // self._square_side
        y_coordinate = y // self._square_side
        return game.ToggleCell(game.Coordinates(x_coordinate, y_coordinate))


class Controller:
    def __init__(self, event_source, handler):
        self._event_source = event_source
        self._handler = handler

    def get(self) -> Iterable[game.Command]:
        for event in self._event_source.events():
            yield self._handler.handle(event)
