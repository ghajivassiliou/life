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

    def test_plot_erases_dead_cells(self, plotter, game_state, canvas):
        plotter.plot(game_state)
        expected = [mock.call(10, 0, 10), mock.call(0, 10, 10), mock.call(10, 10, 10)]
        canvas.erase_square.assert_has_calls(expected, any_order=True)
        assert canvas.erase_square.call_count == len(expected)

    def test_plot_adds_live_cells(self, plotter, game_state, canvas):
        plotter.plot(game_state)
        canvas.add_square.assert_called_once_with(0, 0, 10)
