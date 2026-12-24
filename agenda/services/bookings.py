from django.db import transaction
from django.utils import timezone

from agenda.models import Booking, Calendar
from agenda.slots import HORIZON, Conflict, starts
from agenda.webhooks import enqueue

from .accounts import identify


@transaction.atomic
def book_guest(key, start, *, phone, first_name, last_name):
    client = identify(phone, first_name, last_name)
    return reserve(key, client, start)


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
    enqueue(booking)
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
