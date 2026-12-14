from dataclasses import dataclass


@dataclass(frozen=True)
class LevelInfo:
    level: int
    xp_into_level: int
    xp_needed: int


def xp_for_next_level(level: int) -> int:
    """XP necessário para ir do nível `level` para `level + 1`."""
    return round(100 * level**1.5)


def level_info(xp_total: int) -> LevelInfo:
    remaining = max(0, xp_total)
    level = 1
    needed = xp_for_next_level(level)
    while remaining >= needed:
        remaining -= needed
        level += 1
        needed = xp_for_next_level(level)
    return LevelInfo(level, remaining, needed)


def overall_level(levels: list[int]) -> int:
    if not levels:
        return 1
    return sum(levels) // len(levels)
