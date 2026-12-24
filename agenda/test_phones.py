from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from .phones import normalize_phone


class PhoneTests(SimpleTestCase):
    def test_equivalent_inputs(self):
        for value in (
            "9000000011",
            "89000000011",
            "79000000011",
            "+7 (900) 000-00-11",
            "8 900 000 00 11",
        ):
            with self.subTest(value=value):
                self.assertEqual(normalize_phone(value), "+79000000011")

    def test_invalid_inputs(self):
        for value in (
            "+7",
            "123",
            "0000000000",
            "+7 900 000 00 11 2",
            "8 900 000 00 11 доб. 7",
            "++79000000011",
        ):
            with self.subTest(value=value), self.assertRaises(ValidationError):
                normalize_phone(value)

    def test_explicit_foreign_code(self):
        self.assertEqual(normalize_phone("+44 20 7946 0018"), "+442079460018")
