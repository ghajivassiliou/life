import time
from collections.abc import Iterable
from typing import NamedTuple

import pygame

from life.adapters import pygame_plotter
from life.core import game


class TimedCommand(NamedTuple):
    delay: float
    command: game.Command


class DummyController:
    """
    Simulates the user clicking on cells to form a preselected pattern
    and then running the game for n ticks.
    """

    def __init__(self, script: list[TimedCommand]):
        self._script = script

    def get(self):

        clock = pygame.time.Clock()
        next_due = time.monotonic()

        while True:
            if self._quit_was_passed():
                break

            if time.monotonic() >= next_due and len(self._script) > 0:
                delay, command = self._script.pop(0)
                yield command
                next_due += delay

            clock.tick(30)

    def _quit_was_passed(self):
        return any(event.type == pygame.QUIT for event in pygame.event.get())


def _build_controller(pattern: Iterable[game.Coordinates], n_ticks) -> DummyController:
    toggle_commands = [game.ToggleCell(c) for c in pattern]
    result = [TimedCommand(0.3, cmd) for cmd in toggle_commands] + [
        TimedCommand(0.1, game.Tick())
    ] * n_ticks
    return DummyController(result)


def _build_presenter(dimensions, grid_spacing):
    builder = pygame_plotter.PresenterBuilder()
    builder.with_dimenstions(dimensions)
    builder.with_grid_spacing(grid_spacing)
    return builder.build()


def main():

    width = 40
    height = 20
    presenter = _build_presenter(dimensions=(width, height), grid_spacing=20)
    use_case = game.build_game((width + 2, height + 2))
    glider_coordinates = (
        game.Coordinates(*c)
        for c in (
            (3, 2),
            (4, 3),
            (2, 4),
            (3, 4),
            (4, 4),
        )
    )
    controller = _build_controller(glider_coordinates, 40)

    for command in controller.get():
        use_case.handle(command)
        updated_grid = use_case.get_state()
        presenter.present(updated_grid)

    pygame.quit()


if __name__ == "__main__":
    main()
