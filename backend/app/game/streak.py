from datetime import date, timedelta

STREAK_BONUS_PER_DAY = 0.05
STREAK_BONUS_CAP = 0.5


def current_streak(active_days: set[date], today: date) -> int:
    """Dias consecutivos com atividade, terminando hoje (ou ontem, se hoje ainda não houve)."""
    day = today if today in active_days else today - timedelta(days=1)
    streak = 0
    while day in active_days:
        streak += 1
        day -= timedelta(days=1)
    return streak


def streak_multiplier(streak: int) -> float:
    return 1 + min(STREAK_BONUS_PER_DAY * streak, STREAK_BONUS_CAP)
