from datetime import date

# Bit 0 = segunda ... bit 6 = domingo (igual a date.weekday()).
WEEKDAY_BITS = {i: 1 << i for i in range(7)}
ALL_WEEKDAYS = 0b1111111


def is_due(recurrence_type: str, weekdays: int, due_date: date | None, day: date) -> bool:
    if recurrence_type == "daily":
        return True
    if recurrence_type == "weekdays":
        return bool(weekdays & WEEKDAY_BITS[day.weekday()])
    if recurrence_type == "once":
        return due_date == day
    return False
