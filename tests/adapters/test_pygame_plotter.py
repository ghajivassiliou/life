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

    def test_plot(self, plotter, game_state):
        plotter.plot(game_state)
