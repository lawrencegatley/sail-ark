import pytest

from sailark.clock import Clock
from sailark.rng import RngStreams


def test_clock_labels_years_and_days():
    c = Clock()
    assert c.label() == "Year 1, day 1"
    c.advance(364)
    assert c.label() == "Year 1, day 365"
    c.advance(1)
    assert c.label() == "Year 2, day 1"
    assert c.seconds == 365 * 86_400


def test_clock_refuses_to_run_backwards():
    with pytest.raises(ValueError):
        Clock().advance(-1)


def test_streams_are_reproducible_and_independent():
    a, b = RngStreams(7), RngStreams(7)
    assert a.stream("crew").random() == b.stream("crew").random()
    # Drawing from one stream must not shift another.
    c = RngStreams(7)
    c.stream("system").random(1000)
    assert c.stream("crew").random() == RngStreams(7).stream("crew").random()


def test_different_seeds_differ():
    assert RngStreams(1).stream("x").random() != RngStreams(2).stream("x").random()


def test_stream_state_round_trip():
    a = RngStreams(3)
    a.stream("system").random(5)
    b = RngStreams.from_state(a.state())
    assert a.stream("system").random() == b.stream("system").random()
