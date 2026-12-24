import logging
from datetime import timedelta

import httpx
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Event
from .slots import DURATION

logger = logging.getLogger(__name__)


def enqueue(booking):
    client = booking.client
    Event.objects.create(
        booking=booking,
        payload={
            "type": "booking.created",
            "booking_id": str(booking.key),
            "calendar_id": str(booking.calendar.key),
            "start": booking.start.isoformat(),
            "duration_minutes": DURATION,
            "client": {"name": client.get_full_name(), "phone": client.username},
        },
    )


@transaction.atomic
def claim():
    event = (
        Event.objects.select_for_update(skip_locked=True)
        .filter(delivered=None, due__lte=timezone.now())
        .order_by("due")
        .first()
    )
    if event:
        event.attempts += 1
        event.due = timezone.now() + timedelta(seconds=60)
        event.save(update_fields=["attempts", "due"])
    return event


def deliver(client):
    event = claim()
    if not event:
        return False
    current = Event.objects.filter(pk=event.pk, attempts=event.attempts)
    try:
        client.post(
            settings.WEBHOOK_URL,
            json=event.payload,
            headers={"Idempotency-Key": str(event.pk)},
        ).raise_for_status()
    except httpx.HTTPError as error:
        logger.warning(
            "Webhook %s attempt %s: %s", event.pk, event.attempts, type(error).__name__
        )
        current.update(
            due=timezone.now()
            + timedelta(seconds=min(3600, 2 ** min(12, event.attempts)))
        )
    else:
        if current.update(delivered=timezone.now()):
            logger.info("Delivered booking.created %s", event.pk)
    return True
