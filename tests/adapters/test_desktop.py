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
    TEST_CASES = (
        {
            "provided": (
                desktop.Click(1, 1),
                desktop.TimeElapsed(),
                desktop.Spacebar(),
                desktop.TimeElapsed(),
            ),
            "expected": (game.ToggleCell(game.Coordinates(0, 9)), game.Tick()),
        },
        {
            "provided": (),
            "expected": (),
        },
    )

    @pytest.fixture(params=TEST_CASES)
    def test_case(self, request):
        return request.param

    @pytest.fixture
    def provided(self, test_case):
        return test_case["provided"]

    @pytest.fixture
    def expected(self, test_case):
        return test_case["expected"]

    @pytest.fixture
    def event_source(self, provided):
        # go on after every event, then stop once the script has run
        pause = iter([True] * len(provided) + [False]).__next__
        return desktop.ScriptedEventSource(provided, pause)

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


class TestScriptedEventSource:
    SCRIPT = (desktop.Click(1, 1), desktop.TimeElapsed(), desktop.Spacebar())
    TEST_CASES = (
        pytest.param(
            {"pauses": (True, True, True, False), "expected": SCRIPT},
            id="plays the whole script; keeps going until told to stop",
        ),
        pytest.param(
            {"pauses": (True, False), "expected": SCRIPT[:2]},
            id="stops part way through when told to",
        ),
    )

    @pytest.fixture(params=TEST_CASES)
    def test_case(self, request):
        return request.param

    @pytest.fixture
    def source(self, test_case):
        pause = iter(test_case["pauses"]).__next__
        return desktop.ScriptedEventSource(self.SCRIPT, pause)

    def test_events(self, source, test_case):
        assert tuple(source.events()) == test_case["expected"]


class TestClickOnCell:
    @pytest.fixture
    def settings(self):
        return desktop.DisplaySettings(width=100, height=50, square_length=10)

    @pytest.fixture
    def handler(self, settings):
        transformer = desktop.CoordinateTranformer(settings.height)
        return desktop.ClickHandler(transformer, settings.square_length)

    @pytest.mark.parametrize("cell", [(0, 0), (3, 2), (9, 4)])
    def test_click_toggles_the_same_cell(self, cell, settings, handler):
        coordinates = game.Coordinates(*cell)
        click = desktop.click_on_cell(coordinates, settings)
        _, command = handler.handle(desktop.UIState(), click)
        assert command == game.ToggleCell(coordinates)
