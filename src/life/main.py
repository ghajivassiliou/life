import pygame

from life.adapters import desktop
from life.core import game


def _build_presenter(screen: pygame.Surface, settings: desktop.DisplaySettings):
    builder = desktop.PresenterBuilder()
    builder.with_display_sessings(settings)
    builder.with_screen(screen)
    return builder.build()


def _build_controller(settings: desktop.DisplaySettings, interval_ms: int):
    controller_builder = desktop.ControllerBuilder()
    controller_builder.with_display_settings(settings)
    controller_builder.with_event_source(desktop.PygameEventSource(interval_ms))
    result = controller_builder.build()
    return result


def main():

    width = 40
    height = 20
    grid_spacing = 20
    interval_ms = 500
    display_settings = desktop.DisplaySettings(
        width * grid_spacing, height * grid_spacing, grid_spacing
    )

    with desktop.pygame_screen(
        display_settings.width, display_settings.height
    ) as screen:
        presenter = _build_presenter(screen, display_settings)
        use_case = game.build_game((width + 2, height + 2))
        controller = _build_controller(display_settings, interval_ms)

        for command in controller.get():
            use_case.handle(command)
            updated_grid = use_case.get_state()
            presenter.present(updated_grid)


if __name__ == "__main__":
    main()
