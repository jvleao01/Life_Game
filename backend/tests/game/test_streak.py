from datetime import date, timedelta

import pytest

from app.game.streak import current_streak, streak_multiplier

D = date(2026, 12, 14)


def test_streak_counts_today():
    assert current_streak({D, D - timedelta(1), D - timedelta(2)}, D) == 3


def test_streak_alive_until_end_of_today():
    assert current_streak({D - timedelta(1), D - timedelta(2)}, D) == 2


def test_streak_broken():
    assert current_streak({D - timedelta(2)}, D) == 0


def test_streak_empty():
    assert current_streak(set(), D) == 0


def test_multiplier():
    assert streak_multiplier(0) == 1.0
    assert streak_multiplier(3) == pytest.approx(1.15)
    assert streak_multiplier(30) == 1.5
