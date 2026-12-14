from app.game.leveling import LevelInfo, level_info, overall_level, xp_for_next_level


def test_xp_curve():
    assert xp_for_next_level(1) == 100
    assert xp_for_next_level(2) == 283
    assert xp_for_next_level(4) == 800


def test_level_info_boundaries():
    assert level_info(0) == LevelInfo(1, 0, 100)
    assert level_info(99) == LevelInfo(1, 99, 100)
    assert level_info(100) == LevelInfo(2, 0, 283)
    assert level_info(383) == LevelInfo(3, 0, 520)


def test_level_info_negative_clamped():
    assert level_info(-5) == LevelInfo(1, 0, 100)


def test_overall_level():
    assert overall_level([1, 2, 4]) == 2
    assert overall_level([]) == 1
