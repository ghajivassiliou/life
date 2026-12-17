import pygame

from life.adapters import desktop
from life.core import game


def _build_presenter(dimensions, grid_spacing):
    builder = desktop.PresenterBuilder()
    builder.with_dimenstions(dimensions)
    builder.with_grid_spacing(grid_spacing)
    return builder.build()


def _build_controller(dimensions, grid_spacing):
    display_settings = desktop.DisplaySettings(
        dimensions[0] * grid_spacing, dimensions[1] * grid_spacing, grid_spacing
    )
    controller_builder = desktop.ControllerBuilder()
    controller_builder.with_display_settings(display_settings)
    result = controller_builder.build()
    return result


def main():

    width = 40
    height = 20
    grid_spacing = 20

    presenter = _build_presenter(dimensions=(width, height), grid_spacing=grid_spacing)
    use_case = game.build_game((width + 2, height + 2))
    controller = _build_controller((width, height), grid_spacing)

    for command in controller.get():
        use_case.handle(command)
        updated_grid = use_case.get_state()
        presenter.present(updated_grid)

    pygame.quit()


if __name__ == "__main__":
    main()
