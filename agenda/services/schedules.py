from collections import Counter

from django.db import transaction
from django.utils import timezone

from agenda.models import Calendar
from agenda.slots import DURATION, Conflict, starts


@transaction.atomic
def configure(owner, business, hours, capacity):
    if type(capacity) is not int or not 1 <= capacity <= 1000:
        raise Conflict("Допустимо от 1 до 1000 участников.")
    if not hours:
        raise Conflict("Выберите хотя бы один рабочий день.")
    for day, interval in hours.items():
        opening, closing = interval
        if day not in {str(i) for i in range(7)} or not (
            0 <= opening < closing <= 1440 and closing - opening >= DURATION
        ):
            raise Conflict("Проверьте рабочие дни и часы.")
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
