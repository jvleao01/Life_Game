from datetime import date, timedelta

from app.game.decay import decay_losses

L = date(2026, 12, 1)


def day(n: int) -> date:
    return L + timedelta(days=n)


def test_grace_period_no_loss():
    assert decay_losses(500, L, day(1), day(3)) == []


def test_third_idle_day_loses_2_percent():
    # 500 XP -> nível 3, precisa 520 -> perda round(10.4) = 10
    assert decay_losses(500, L, day(3), day(4)) == [(day(3), 10)]


def test_minimum_loss_scales_with_level_one():
    # nível 1 precisa 100 -> perda 2
    assert decay_losses(10, L, day(3), day(4)) == [(day(3), 2)]


def test_never_below_zero():
    losses = decay_losses(3, L, day(3), day(10))
    assert sum(x for _, x in losses) == 3


def test_zero_xp_has_no_losses():
    assert decay_losses(0, L, day(3), day(10)) == []


def test_level_drop_changes_loss():
    # 101 XP (nível 2, perda 6) -> 95 (nível 1, perda 2)
    assert decay_losses(101, L, day(3), day(5)) == [(day(3), 6), (day(4), 2)]


def test_empty_range():
    assert decay_losses(500, L, day(5), day(5)) == []
