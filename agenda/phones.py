"""One canonical account identifier for typing, pasting and autofill."""

import re

import phonenumbers
from django.core.exceptions import ValidationError


def normalize_phone(value):
    if not re.fullmatch(r"\+?[0-9()\s.\-–—]+", value):
        raise ValidationError("Введите номер без букв и добавочных цифр.")
    digits = re.sub(r"[^0-9]", "", value)
    if not value.startswith("+"):
        if len(digits) == 11 and digits[0] in "78":
            digits = digits[1:]
        if len(digits) != 10:
            raise ValidationError(
                "Введите 10 цифр после +7 или другой номер с кодом страны."
            )
        digits = "7" + digits
    if digits.startswith("7") and len(digits) != 11:
        raise ValidationError("После +7 должно быть 10 цифр.")
    try:
        number = phonenumbers.parse("+" + digits, None)
    except phonenumbers.NumberParseException:
        raise ValidationError("Проверьте код страны и номер телефона.") from None
    if not phonenumbers.is_valid_number(number):
        raise ValidationError("Проверьте код и цифры номера телефона.")
    return phonenumbers.format_number(number, phonenumbers.PhoneNumberFormat.E164)
