from collections import Counter
from datetime import timedelta

from django.utils import timezone

from .models import Booking
from .slots import HORIZON, starts


def upcoming(calendar):
    return (
        calendar.booking_set.filter(start__gt=timezone.now(), cancelled=None)
        .select_related("client")
        .order_by("start", "created")
    )


def appointments(client):
    items = (
        Booking.objects.filter(client=client)
        .select_related("calendar__owner")
        .order_by("start")
    )
    now = timezone.now()
    return items.filter(start__gt=now, cancelled=None), items.exclude(
        start__gt=now, cancelled=None
    ).reverse()


def available(calendar, client=None):
    now = timezone.localtime()
    active = calendar.booking_set.filter(start__gt=now, cancelled=None)
    counts = Counter()
    booked = set()
    for start, client_id in active.values_list("start", "client_id"):
        counts[start] += 1
        if client and client_id == client.pk:
            booked.add(start)
    for offset in range(HORIZON):
        day = now.date() + timedelta(days=offset)
        slots = [
            (s, calendar.capacity - counts[s])
            for s in starts(calendar.hours, day)
            if s > now and s not in booked and counts[s] < calendar.capacity
        ]
        if slots:
            yield day, slots
