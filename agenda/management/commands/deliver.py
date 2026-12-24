import signal
from threading import Event as StopFlag

import httpx
from django.core.management.base import BaseCommand
from django.db import close_old_connections

from agenda.webhooks import deliver


class Command(BaseCommand):
    def handle(self, *args, **kwargs):
        stopping = StopFlag()
        signal.signal(signal.SIGTERM, lambda *_: stopping.set())
        with httpx.Client(timeout=5, trust_env=False) as client:
            while not stopping.is_set():
                close_old_connections()
                if not deliver(client):
                    stopping.wait(1)
