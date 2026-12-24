import phonenumbers
from django import forms
from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError

DAYS = [
    "Понедельник",
    "Вторник",
    "Среда",
    "Четверг",
    "Пятница",
    "Суббота",
    "Воскресенье",
]


class PhoneForm(forms.Form):
    phone = forms.CharField(
        label="Телефон",
        max_length=30,
        widget=forms.TextInput(
            attrs={
                "type": "tel",
                "autocomplete": "tel",
                "placeholder": "+7 900 000-00-00",
            }
        ),
    )
    code = forms.CharField(
        label="Код подтверждения",
        help_text="Тестовый код — 0000",
        widget=forms.TextInput(
            attrs={
                "autocomplete": "one-time-code",
                "inputmode": "numeric",
                "maxlength": 4,
                "placeholder": "0000",
            }
        ),
    )

    def clean_phone(self):
        try:
            number = phonenumbers.parse(self.cleaned_data["phone"], "RU")
            if phonenumbers.is_possible_number(number) and not number.extension:
                return phonenumbers.format_number(
                    number, phonenumbers.PhoneNumberFormat.E164
                )
        except phonenumbers.NumberParseException:
            pass
        raise ValidationError("Проверьте номер телефона.")

    def clean_code(self):
        if not settings.DEMO_OTP or self.cleaned_data["code"] != settings.DEMO_OTP:
            raise ValidationError("Неверный код подтверждения.")
        return self.cleaned_data["code"]

    def account(self):
        data = self.cleaned_data
        return User.objects.filter(username=data["phone"], is_active=True).first()


class Identity(PhoneForm):
    first_name = forms.CharField(
        label="Имя",
        max_length=60,
        widget=forms.TextInput(attrs={"autocomplete": "given-name"}),
    )
    last_name = forms.CharField(
        label="Фамилия",
        max_length=60,
        widget=forms.TextInput(attrs={"autocomplete": "family-name"}),
    )
    field_order = ["first_name", "last_name", "phone", "code"]

    def identify(self):
        d = self.cleaned_data
        user, _ = User.objects.get_or_create(
            username=d["phone"],
            defaults={
                "first_name": d["first_name"],
                "last_name": d["last_name"],
                "password": "!",
            },
        )
        if not user.is_active:
            raise ValidationError("Доступ закрыт.")
        return user


class Registration(Identity):
    business = forms.CharField(
        label="Название бизнеса",
        required=False,
        max_length=90,
        widget=forms.TextInput(attrs={"placeholder": "Необязательно"}),
    )
    field_order = ["first_name", "last_name", "business", "phone", "code"]


class Schedule(forms.Form):
    business = forms.CharField(
        label="Название бизнеса",
        required=False,
        max_length=90,
        widget=forms.TextInput(attrs={"placeholder": "Ваше имя, если оставить пустым"}),
    )
    mode = forms.ChoiceField(
        widget=forms.RadioSelect,
        choices=[("solo", "Индивидуально"), ("group", "В группе")],
    )
    capacity = forms.IntegerField(required=False, min_value=2, max_value=1000)
    days = forms.MultipleChoiceField(
        choices=list(enumerate(DAYS)),
        error_messages={"required": "Выберите хотя бы один рабочий день."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound and self.data.get("mode") == "solo":
            self.fields["capacity"].disabled = True
            self.initial["capacity"] = None

    def clean(self):
        data = super().clean()
        if data.get("mode") == "solo":
            data["capacity"] = 1
        elif (
            data.get("mode") == "group" and "capacity" in data and not data["capacity"]
        ):
            self.add_error("capacity", "Укажите от 2 до 1000 участников.")

        interval = forms.TimeField(input_formats=["%H:%M"])
        data["hours"] = {}
        for i in data.get("days", []):
            try:
                begin, end = [
                    interval.clean(self.data.get(key + i)) for key in ("from", "to")
                ]
            except ValidationError:
                raise ValidationError(
                    f"{DAYS[int(i)]} — укажите начало и конец рабочего дня."
                ) from None
            a, b = [t.hour * 60 + t.minute for t in (begin, end)]
            if b - a < 60:
                raise ValidationError(
                    f"{DAYS[int(i)]} — укажите интервал не короче часа в пределах дня."
                )
            data["hours"][i] = [a, b]
        return data
