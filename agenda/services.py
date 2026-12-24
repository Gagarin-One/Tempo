from collections import Counter
from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from .models import Booking, Calendar, Event

HORIZON = 42


class Conflict(Exception):
    pass


def starts(hours, day):
    hours_for_day = hours.get(str(day.weekday()))
    if hours_for_day:
        opening, closing = hours_for_day
        midnight = datetime.combine(day, time.min, timezone.get_current_timezone())
        for minute in range(opening, closing - 59, 60):
            yield midnight + timedelta(minutes=minute)


def available(calendar):
    now = timezone.localtime()
    counts = Counter(
        calendar.booking_set.filter(start__gt=now, cancelled=None).values_list(
            "start", flat=True
        )
    )
    for offset in range(HORIZON):
        day = now.date() + timedelta(days=offset)
        slots = [
            (s, calendar.capacity - counts[s])
            for s in starts(calendar.hours, day)
            if s > now and counts[s] < calendar.capacity
        ]
        if slots:
            yield day, slots


@transaction.atomic
def configure(owner, business, hours, capacity):
    cal, _ = Calendar.objects.select_for_update().get_or_create(owner=owner)
    scheduled = Counter(
        cal.booking_set.filter(start__gt=timezone.now(), cancelled=None).values_list(
            "start", flat=True
        )
    )
    for start, count in scheduled.items():
        local = timezone.localtime(start)
        if count > capacity or local not in starts(hours, local.date()):
            raise Conflict(
                f"На {local:%d.%m в %H:%M} уже есть записи ({count}). Сохраните этот час и достаточно мест."
            )
    cal.hours, cal.capacity, cal.business = hours, capacity, business
    cal.save()
    return cal


@transaction.atomic
def reserve(key, client, start):
    # All writers of a schedule lock its row before re-reading availability.
    cal = Calendar.objects.select_for_update().get(key=key)
    now = timezone.localtime()
    if not (
        start > now
        and 0 <= (start.date() - now.date()).days < HORIZON
        and start in starts(cal.hours, start.date())
    ):
        raise Conflict("Это время уже недоступно. Выберите другой час.")
    active = cal.booking_set.filter(start=start, cancelled=None)
    if active.filter(client=client).exists():
        raise Conflict("Вы уже записаны на это время.")
    if active.count() >= cal.capacity:
        raise Conflict("Последнее место уже заняли. Выберите другое время.")
    booking = Booking.objects.create(calendar=cal, client=client, start=start)
    Event.objects.create(
        booking=booking,
        payload={
            "type": "booking.created",
            "booking_id": str(booking.key),
            "calendar_id": str(cal.key),
            "start": start.isoformat(),
            "duration_minutes": 60,
            "client": {"name": client.get_full_name(), "phone": client.username},
        },
    )
    return booking


@transaction.atomic
def cancel(client, key):
    booking = Booking.objects.filter(client=client, key=key).first()
    if not booking:
        raise Conflict("Запись не найдена.")
    Calendar.objects.select_for_update().get(pk=booking.calendar_id)
    if not Booking.objects.filter(
        pk=booking.pk, start__gt=timezone.now(), cancelled=None
    ).update(cancelled=timezone.now()):
        raise Conflict("Запись уже отменена или началась.")
