from datetime import datetime, time, timedelta

from django.utils import timezone

DURATION = 60
HORIZON = 42


class Conflict(Exception):
    pass


def starts(hours, day):
    hours_for_day = hours.get(str(day.weekday()))
    if hours_for_day:
        opening, closing = hours_for_day
        midnight = datetime.combine(day, time.min, timezone.get_current_timezone())
        for minute in range(opening, closing - DURATION + 1, DURATION):
            yield midnight + timedelta(minutes=minute)
