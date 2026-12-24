from secrets import token_urlsafe
from unittest import TestCase

from django.core.exceptions import ImproperlyConfigured

from .deployment import validate_https


class DeploymentTests(TestCase):
    def test_https_rejects_demo_settings(self):
        valid = dict(
            secret=token_urlsafe(64),
            hosts=["calendar.example.org"],
            password=token_urlsafe(),
            webhook="https://receiver.example.org/events",
            demo_code=None,
        )
        validate_https(**valid)
        for key, value in dict(
            secret="test",
            hosts=["*"],
            password="tempo-local",
            webhook="http://receiver/events",
            demo_code="0000",
        ).items():
            with self.subTest(key=key), self.assertRaises(ImproperlyConfigured):
                validate_https(**(valid | {key: value}))
