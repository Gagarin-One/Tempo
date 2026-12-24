from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import httpx
from django.contrib.auth.models import User
from django.db import connections, transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .management.commands.deliver import deliver
from .models import Booking, Event
from .services import Conflict, available, cancel, configure, reserve, starts


def setup(test):
    test.owner = User.objects.create_user("+79000000000")
    test.people = [User.objects.create_user(f"+7900000000{i}") for i in range(1, 7)]
    day = timezone.localdate() + timedelta(days=1)
    test.hours = {str(day.weekday()): [570, 700]}
    test.cal = configure(test.owner, "Мастерская", test.hours, 1)
    test.slot = next(starts(test.hours, day))


class ParallelTests(TransactionTestCase):
    def setUp(self):
        setup(self)

    def race(self, capacity):
        configure(self.owner, "Мастерская", self.hours, capacity)
        barrier = Barrier(len(self.people))

        def attempt(person):
            try:
                barrier.wait(timeout=10)
                reserve(self.cal.key, person, self.slot)
                return True
            except Conflict:
                return False
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=len(self.people)) as pool:
            self.assertEqual(sum(pool.map(attempt, self.people)), capacity)
        self.assertEqual(Booking.objects.count(), capacity)
        self.assertEqual(Event.objects.count(), capacity)

    def test_solo(self):
        self.race(1)

    def test_group(self):
        self.race(3)


@override_settings(DEMO_OTP="0000")
class BookingTests(TestCase):
    def setUp(self):
        setup(self)
        self.person = self.people[0]
        self.path = reverse("public", args=[self.cal.key])

    def test_full_slot_reopens_after_owner_cancels(self):
        b = reserve(self.cal.key, self.person, self.slot)
        self.assertNotEqual(next(available(self.cal))[1][0][0], self.slot)
        self.client.force_login(self.people[1])
        self.client.post(reverse("cancel", args=[b.key]))
        b.refresh_from_db()
        self.assertIsNone(b.cancelled)
        cancel(self.person, b.key)
        self.assertEqual(next(available(self.cal))[1][0], (self.slot, 1))
        reserve(self.cal.key, self.people[1], self.slot)

    def test_duration_and_invalid_time(self):
        self.assertEqual(
            [x.strftime("%H:%M") for x in starts(self.hours, self.slot.date())],
            ["09:30", "10:30"],
        )
        for t in (
            self.slot + timedelta(minutes=1),
            self.slot - timedelta(days=7),
            self.slot + timedelta(days=42),
        ):
            with self.assertRaises(Conflict):
                reserve(self.cal.key, self.person, t)

    def test_stale_selection(self):
        configure(self.owner, "Мастерская", {str(self.slot.weekday()): [720, 780]}, 1)
        with self.assertRaises(Conflict):
            reserve(self.cal.key, self.person, self.slot)

    def test_cannot_remove_booked_hours_or_lower_limit(self):
        configure(self.owner, "Группа", self.hours, 2)
        reserve(self.cal.key, self.people[0], self.slot)
        reserve(self.cal.key, self.people[1], self.slot)
        for hours, n in [(self.hours, 1), ({}, 2)]:
            with self.assertRaises(Conflict):
                configure(self.owner, "Группа", hours, n)

    def test_duplicate_even_in_group(self):
        configure(self.owner, "Группа", self.hours, 2)
        reserve(self.cal.key, self.person, self.slot)
        with self.assertRaises(Conflict):
            reserve(self.cal.key, self.person, self.slot)
        self.assertEqual(Event.objects.count(), 1)

    def test_bad_code_then_normalized_phone(self):
        d = dict(
            first_name="Иван",
            last_name="Котов",
            phone="8 (900) 000-00-01",
            code="1234",
            slot=self.slot.strftime("%Y-%m-%dT%H:%M"),
        )
        self.assertContains(self.client.post(self.path, d), "Неверный код")
        self.assertFalse(Booking.objects.exists())
        self.assertRedirects(
            self.client.post(self.path, d | {"code": "0000"}), "/mine/"
        )
        self.assertEqual(Booking.objects.get().client, self.person)

    def test_private_details(self):
        reserve(self.cal.key, self.person, self.slot)
        self.assertNotContains(self.client.get(self.path), self.person.username)
        self.client.force_login(self.owner)
        self.assertContains(self.client.get("/studio/"), self.person.username)
        self.assertNotContains(self.client.get("/mine/"), self.person.username)

    def test_delivery_retry(self):
        b = reserve(self.cal.key, self.person, self.slot)
        requests = []

        def receiver(request):
            requests.append(request)
            return httpx.Response(503 if len(requests) == 1 else 202)

        with httpx.Client(transport=httpx.MockTransport(receiver)) as client:
            self.assertTrue(deliver(client))
            self.assertFalse(deliver(client))
            Event.objects.update(due=timezone.now())
            self.assertTrue(deliver(client))
            self.assertFalse(deliver(client))
        self.assertEqual(
            requests[0].headers["Idempotency-Key"],
            requests[1].headers["Idempotency-Key"],
        )
        self.assertEqual(Event.objects.get().payload["booking_id"], str(b.key))
        self.assertIsNotNone(Event.objects.get().delivered)

    def test_rollback(self):
        with transaction.atomic():
            reserve(self.cal.key, self.person, self.slot)
            transaction.set_rollback(True)
        self.assertFalse(Booking.objects.exists())
        self.assertFalse(Event.objects.exists())

    def test_registration_login_and_optional_title(self):
        data = {
            "phone": "+79000000999",
            "code": "0000",
            "first_name": "Елена",
            "last_name": "Климова",
        }
        self.assertContains(
            self.client.post("/register/", data | {"code": "9999"}), "Неверный код"
        )
        self.assertFalse(User.objects.filter(username=data["phone"]).exists())
        self.client.post("/register/", data)
        user = User.objects.get(username=data["phone"])
        self.assertEqual(user.calendar.title, "Елена Климова")
        self.client.post("/logout/")
        self.assertContains(
            self.client.post("/login/", data | {"code": "9999"}), "Неверный код"
        )
        self.assertRedirects(self.client.get("/studio/"), "/login/?next=/studio/")
        self.client.post("/login/", data)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_short_schedule_and_disabled_days(self):
        self.client.force_login(self.owner)
        post = {
            "days": ["0"],
            "from0": "08:00",
            "to0": "08:59",
            "mode": "group",
            "capacity": "3",
        }
        self.assertContains(self.client.post("/schedule/", post), "не короче часа")
        self.cal.refresh_from_db()
        self.assertEqual(self.cal.hours, self.hours)
        self.client.post("/schedule/", post | {"to0": "13:00"})
        self.cal.refresh_from_db()
        self.assertEqual(self.cal.hours, {"0": [480, 780]})
        self.assertEqual(self.cal.capacity, 3)
