from datetime import datetime, date


def next_year(month: int, day: int) -> datetime:
    return datetime(date.today().year, month, day)
