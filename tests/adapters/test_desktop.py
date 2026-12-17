from unittest import mock

import pytest

from life.adapters import desktop
from life.core import game


class TestPresenter:
    @pytest.fixture
    def dimensions(self):
        return (2, 2)

    @pytest.fixture
    def game_state(self, dimensions):
        return game.GameState(frozenset({game.Coordinates(0, 0)}), dimensions)

    @pytest.fixture
    def display_settings(self, dimensions):
        grid_spacing = 10
        return desktop.DisplaySettings(
            dimensions[0] * grid_spacing, dimensions[1] * grid_spacing, grid_spacing
        )

    @pytest.fixture
    def view(self):
        return mock.create_autospec(desktop.View, instance=True)

    @pytest.fixture
    def plotter(self, display_settings, view):
        builder = desktop.PresenterBuilder()
        builder.with_display_sessings(display_settings)
        builder.with_view(view)
        return builder.build()

    def test_plot_renders_every_cell(self, plotter, game_state, view):
        view_model = plotter.present(game_state)

        expected = [
            desktop.SquareSpec(10, 0, 10, False),
            desktop.SquareSpec(0, 10, 10, False),
            desktop.SquareSpec(10, 10, 10, False),
            desktop.SquareSpec(0, 0, 10, True),
        ]
        assert sorted(view_model) == sorted(expected)
        view.render.assert_called_with(view_model)


class TestCoordinateTranformer:
    def test(self):
        transformer = desktop.CoordinateTranformer(20)
        side = 5
        world = (3, 3)
        screen = (3, 12)

        assert transformer.to_screen(*world, side) == screen
        assert transformer.to_world(*screen, side) == world


class TestController:
    @pytest.fixture
    def provided(self):
        return (
            desktop.Click(1, 1),
            desktop.TimeElapsed(),
            desktop.Spacebar(),
            desktop.TimeElapsed(),
        )

    @pytest.fixture
    def expected(self):
        return (game.ToggleCell(game.Coordinates(0, 9)), game.Tick())

    @pytest.fixture
    def event_source(self, provided):
        result = mock.create_autospec(desktop.EventSource)
        result.events = lambda: provided
        return result

    @pytest.fixture
    def controller(self, event_source):
        builder = desktop.ControllerBuilder()
        builder.with_display_settings(
            desktop.DisplaySettings(height=100, square_length=10)
        )
        builder.with_event_source(event_source)
        result = builder.build()
        return result

    def test_get(self, controller, expected):
        observed = tuple(controller.get())
        assert observed == expected
