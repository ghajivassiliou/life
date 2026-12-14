from unittest import mock

import pytest

from life.adapters import pygame_plotter
from life.core import game


class TestPlotter:
    @pytest.fixture
    def game_state(self):
        return game.GameState(frozenset({game.Coordinates(0, 0)}), (2, 2))

    @pytest.fixture
    def canvas(self):
        return mock.create_autospec(pygame_plotter._Canvas, instance=True)

    @pytest.fixture
    def plotter(self, game_state, canvas):
        builder = pygame_plotter.PlotterBuilder()
        builder.with_dimenstions(game_state.dimensions)
        builder.with_grid_spacing(10)
        builder.with_canvas(canvas)
        return builder.build()

    def test_plot_renders_every_cell(self, plotter, game_state, canvas):
        view_model = plotter.present(game_state)

        expected = [
            pygame_plotter.SquareSpec(10, 0, 10, False),
            pygame_plotter.SquareSpec(0, 10, 10, False),
            pygame_plotter.SquareSpec(10, 10, 10, False),
            pygame_plotter.SquareSpec(0, 0, 10, True),
        ]
        assert sorted(view_model) == sorted(expected)
        canvas.render.assert_called_with(view_model)
