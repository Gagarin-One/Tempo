import logging
import signal
from datetime import timedelta
from threading import Event as StopFlag

import httpx
from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import close_old_connections, transaction
from django.utils import timezone

from agenda.models import Event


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
        logging.getLogger(__name__).warning(
            "Webhook %s attempt %s: %s", event.pk, event.attempts, type(error).__name__
        )
        current.update(
            due=timezone.now()
            + timedelta(seconds=min(3600, 2 ** min(12, event.attempts)))
        )
    else:
        current.update(delivered=timezone.now())
        print(f"Delivered booking.created {event.pk}")
    return True


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        stopping = StopFlag()
        signal.signal(signal.SIGTERM, lambda *_: stopping.set())
        with httpx.Client(timeout=5, trust_env=False) as client:
            while not stopping.is_set():
                close_old_connections()
                if not deliver(client):
                    stopping.wait(1)
