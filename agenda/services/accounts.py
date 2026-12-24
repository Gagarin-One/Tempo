from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction

from agenda.models import Calendar


def account(phone):
    return User.objects.filter(username=phone, is_active=True).first()


def identify(phone, first_name, last_name):
    user, _ = User.objects.get_or_create(
        username=phone,
        defaults={"first_name": first_name, "last_name": last_name, "password": "!"},
    )
    if not user.is_active:
        raise ValidationError("Доступ закрыт.")
    return user


@transaction.atomic
def register_owner(*, phone, first_name, last_name, business):
    user = identify(phone, first_name, last_name)
    Calendar.objects.get_or_create(owner=user, defaults={"business": business})
    return user
