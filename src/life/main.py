import pygame

from life.adapters import desktop
from life.core import game


def _build_presenter(screen: pygame.Surface, settings: desktop.DisplaySettings):
    builder = desktop.PresenterBuilder()
    builder.with_display_sessings(settings)
    builder.with_screen(screen)
    return builder.build()


def _build_controller(
    settings: desktop.DisplaySettings,
    interval_ms: int,
    scripted: bool = True,
):
    controller_builder = desktop.ControllerBuilder()
    controller_builder.with_display_settings(settings)
    if scripted:
        controller_builder.with_event_source(
            desktop.ScriptedEventSource(
                _glider_script(settings, 400), desktop.pygame_pause(interval_ms)
            )
        )
    else:
        controller_builder.with_event_source(desktop.PygameEventSource(interval_ms))
    result = controller_builder.build()
    return result


def _glider_script(
    settings: desktop.DisplaySettings, n_ticks: int
) -> list[desktop.InputEvent]:
    glider = [(3, 2), (4, 3), (2, 4), (3, 4), (4, 4)]
    cells = [game.Coordinates(x, y) for x, y in glider]
    clicks = [desktop.click_on_cell(cell, settings) for cell in cells]
    return [*clicks, *[desktop.TimeElapsed()] * n_ticks]


def main():

    width = 100
    height = 50
    grid_spacing = 10
    interval_ms = 500
    display_settings = desktop.DisplaySettings(
        width * grid_spacing, height * grid_spacing, grid_spacing
    )

    with desktop.pygame_screen(
        display_settings.width, display_settings.height
    ) as screen:
        presenter = _build_presenter(screen, display_settings)
        use_case = game.build_game((width, height))
        controller = _build_controller(display_settings, interval_ms)

        for command in controller.get():
            use_case.handle(command)
            updated_grid = use_case.get_state()
            presenter.present(updated_grid)


if __name__ == "__main__":
    main()
