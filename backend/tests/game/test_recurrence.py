from datetime import date

from app.game.recurrence import is_due


def test_daily_always_due():
    assert is_due("daily", 0, None, date(2026, 12, 14))


def test_weekdays_mask():
    mon_wed = (1 << 0) | (1 << 2)
    assert is_due("weekdays", mon_wed, None, date(2026, 12, 14))  # segunda
    assert not is_due("weekdays", mon_wed, None, date(2026, 12, 15))  # terça
    assert is_due("weekdays", mon_wed, None, date(2026, 12, 16))  # quarta


def test_once_only_on_date():
    assert is_due("once", 0, date(2026, 12, 14), date(2026, 12, 14))
    assert not is_due("once", 0, date(2026, 12, 14), date(2026, 12, 15))


def test_unknown_type_not_due():
    assert not is_due("monthly", 0, None, date(2026, 12, 14))
