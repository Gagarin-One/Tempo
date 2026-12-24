from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.urls import reverse

from agenda.models import Calendar
from agenda.services.schedules import configure


class Command(BaseCommand):
    help = "Создать два демонстрационных календаря, не изменяя существующие"

    @transaction.atomic
    def handle(self, *args, **kwargs):
        if settings.DEMO_OTP != "0000":
            raise CommandError("Доступно только в деморежиме")
        for phone, name, surname, business, limit in [
            ("+79000000011", "Полина", "Белова", "Atelier Forma", 1),
            ("+79000000022", "Марк", "Серов", "Студия движения", 3),
        ]:
            owner, new = User.objects.get_or_create(
                username=phone,
                defaults={"first_name": name, "last_name": surname, "password": "!"},
            )
            if new:
                cal = configure(
                    owner, business, {str(i): [600, 1140] for i in range(7)}, limit
                )
            else:
                cal = Calendar.objects.filter(owner=owner, business=business).first()
                if not cal:
                    raise CommandError(f"Демонстрационный номер {phone} занят")
            self.stdout.write(
                f"{business} · {phone} · {reverse('public', args=[cal.key])}"
            )
