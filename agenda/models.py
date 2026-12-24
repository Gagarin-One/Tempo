import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class Calendar(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    business = models.CharField(max_length=90, blank=True)
    hours = models.JSONField(default=dict)
    capacity = models.PositiveSmallIntegerField(default=1)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(capacity__gte=1), name="nonempty_group"
            )
        ]

    def __str__(self):
        return self.title

    @property
    def title(self):
        return self.business or self.owner.get_full_name()


class Booking(models.Model):
    key = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    calendar = models.ForeignKey(Calendar, on_delete=models.PROTECT)
    client = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    start = models.DateTimeField()
    created = models.DateTimeField(auto_now_add=True)
    cancelled = models.DateTimeField(null=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["calendar", "start"],
                condition=models.Q(cancelled=None),
                name="active_slots",
            ),
            models.Index(fields=["client", "start"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["calendar", "client", "start"],
                condition=models.Q(cancelled=None),
                name="unique_attendee",
            )
        ]

    def __str__(self):
        return str(self.key)


class Event(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    booking = models.OneToOneField(Booking, on_delete=models.PROTECT)
    payload = models.JSONField()
    attempts = models.PositiveIntegerField(default=0)
    due = models.DateTimeField(default=timezone.now, db_index=True)
    delivered = models.DateTimeField(null=True)

    def __str__(self):
        return str(self.pk)
