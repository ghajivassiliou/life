from unittest import mock

import pytest

from life.adapters import desktop
from life.core import game


class TestPresenter:
    @pytest.fixture
    def game_state(self):
        return game.GameState(frozenset({game.Coordinates(0, 0)}), (2, 2))

    @pytest.fixture
    def view(self):
        return mock.create_autospec(desktop.View, instance=True)

    @pytest.fixture
    def plotter(self, game_state, view):
        builder = desktop.PresenterBuilder()
        builder.with_dimenstions(game_state.dimensions)
        builder.with_grid_spacing(10)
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
