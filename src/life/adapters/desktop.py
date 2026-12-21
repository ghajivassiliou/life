import contextlib
import copy
import dataclasses
from collections.abc import Callable, Iterable, Iterator
from typing import NamedTuple, Protocol

import pygame

from life.core import game

Colour = tuple[int, int, int]


@dataclasses.dataclass(frozen=True, slots=True)
class DisplaySettings:
    width: int = 400  # pixels
    height: int = 200  # pixels
    square_length: int = 20  # pixels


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


@contextlib.contextmanager
def pygame_screen(width: int, height: int) -> Iterator[pygame.Surface]:
    screen = pygame.display.set_mode((width, height))
    try:
        yield screen
    finally:
        pygame.quit()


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
        self._settings = DisplaySettings()

    def build(self) -> Presenter:
        return Presenter(self.view, self._settings.square_length)

    def with_display_sessings(self, settings: DisplaySettings):
        self._settings = settings

    def with_view(self, view: View):
        self._view = view

    def with_screen(self, screen: pygame.Surface):
        self._screen = screen

    @property
    def view(self) -> View:
        if self._view:
            return self._view
        else:
            transformer = CoordinateTranformer(self._settings.height)
            cv = _PygameView(self._screen, transformer)
            return cv


@dataclasses.dataclass(frozen=True, slots=True)
class UIState:
    ticking: bool = True


@dataclasses.dataclass(frozen=True, slots=True)
class Click:
    x: int  # screen pixels, as pygame reports them
    y: int


@dataclasses.dataclass(frozen=True, slots=True)
class TimeElapsed:
    pass


@dataclasses.dataclass(frozen=True, slots=True)
class Spacebar:
    pass


InputEvent = Click | TimeElapsed | Spacebar


class EventSource(Protocol):
    def events(self) -> Iterable[InputEvent]: ...


class PygameEventSource:
    """
    Left clicks and space bar presses from the pygame window, plus a TimeElapsed
    every interval_ms, until the window is closed.
    """

    def __init__(self, interval_ms: int):
        self._interval_ms = interval_ms
        self._timer_event = pygame.event.custom_type()

    def events(self) -> Iterable[InputEvent]:
        pygame.time.set_timer(self._timer_event, self._interval_ms)
        try:
            while True:
                event = pygame.event.wait()
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    yield Click(*event.pos)
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    yield Spacebar()
                elif event.type == self._timer_event:
                    yield TimeElapsed()
        finally:
            pygame.time.set_timer(self._timer_event, 0)  # 0 stops the timer


class ScriptedEventSource:
    """
    Plays back a fixed list of input events, calling pause() after each one.
    pause() returns False once the user wants to stop. After the script has
    run, it keeps pausing until then, so the window stays open.
    """

    def __init__(self, script: Iterable[InputEvent], pause: Callable[[], bool]):
        self._script = list(script)
        self._pause = pause

    def events(self) -> Iterator[InputEvent]:
        for event in self._script:
            yield event
            if not self._pause():
                return

        while self._pause():
            pass


def pygame_pause(interval_ms: int) -> Callable[[], bool]:
    """A pause for ScriptedEventSource: waits, then reports whether to go on."""

    def pause() -> bool:
        pygame.time.wait(interval_ms)
        return not any(event.type == pygame.QUIT for event in pygame.event.get())

    return pause


def click_on_cell(cell: game.Coordinates, settings: DisplaySettings) -> Click:
    """The Click a user would make in the middle of the given cell."""
    side = settings.square_length
    centre_x = cell.x * side + side // 2
    centre_y = cell.y * side + side // 2
    transformer = CoordinateTranformer(settings.height)
    return Click(*transformer.to_screen(centre_x, centre_y, 1))


class EventHandler(Protocol):
    def can_handle(self, event: InputEvent) -> bool: ...

    def handle(
        self, state: UIState, event: InputEvent
    ) -> tuple[UIState, game.Command]: ...


class ClickHandler:
    def __init__(self, transformer: CoordinateTranformer, square_side):
        self._transformer = transformer
        self._square_side = square_side

    def can_handle(self, event: InputEvent):
        return isinstance(event, Click)

    def handle(self, state: UIState, click: Click) -> tuple[UIState, game.ToggleCell]:
        x, y = self._transformer.to_world(click.x, click.y, 1)
        x_coordinate = x // self._square_side
        y_coordinate = y // self._square_side
        return state, game.ToggleCell(game.Coordinates(x_coordinate, y_coordinate))


class TimeElapsedHandler:
    def can_handle(self, event: InputEvent) -> bool:
        return isinstance(event, TimeElapsed)

    def handle(
        self, state: UIState, event: InputEvent
    ) -> tuple[UIState, game.Tick | None]:
        result = game.Tick() if state.ticking else None
        return state, result


class SpacebarHandler:
    def can_handle(self, event: InputEvent) -> bool:
        return isinstance(event, Spacebar)

    def handle(self, state: UIState, event: InputEvent) -> tuple[UIState, None]:
        new_state = copy.deepcopy(state)
        new_state = UIState(ticking=not state.ticking)
        return new_state, None


class Controller:
    def __init__(self, event_source, handlers, state: UIState):
        self._event_source = event_source
        self._handlers = handlers
        self._state = state

    def get(self) -> Iterable[game.Command]:
        for event in self._event_source.events():
            for handler in self._handlers:
                if handler.can_handle(event):
                    self._state, command = handler.handle(self._state, event)
                    if command:
                        yield command


class ControllerBuilder:
    def __init__(self):
        self._settings: DisplaySettings = DisplaySettings()
        self._event_source: EventSource | None = None

    def build(self):
        transformer = CoordinateTranformer(self._settings.height)
        handlers = (
            ClickHandler(transformer, self._settings.square_length),
            SpacebarHandler(),
            TimeElapsedHandler(),
        )
        return Controller(self.event_source, handlers, UIState())

    def with_display_settings(self, settings: DisplaySettings):
        self._settings = settings

    def with_event_source(self, source: EventSource):
        self._event_source = source

    @property
    def event_source(self) -> EventSource:
        if not self._event_source:
            raise ValueError("Event source not provided")
        return self._event_source
