from datetime import date, timedelta

from app.game.leveling import level_info, xp_for_next_level

GRACE_DAYS = 2
DECAY_RATE = 0.02


def decay_losses(xp_total: int, last_activity: date, start: date, end: date) -> list[tuple[date, int]]:
    """Perdas diárias de XP para os dias em [start, end).

    Um dia só gera perda se já passaram mais de GRACE_DAYS dias desde a última
    atividade. A perda é 2% do XP necessário para o nível atual (mínimo 1) e
    nunca leva o XP abaixo de zero.
    """
    losses: list[tuple[date, int]] = []
    xp = max(0, xp_total)
    day = start
    while day < end and xp > 0:
        if (day - last_activity).days > GRACE_DAYS:
            level = level_info(xp).level
            loss = min(xp, max(1, round(DECAY_RATE * xp_for_next_level(level))))
            losses.append((day, loss))
            xp -= loss
        day += timedelta(days=1)
    return losses
