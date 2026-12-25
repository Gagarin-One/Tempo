from django.contrib.auth import login, logout
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from agenda.forms import PhoneForm, Registration
from agenda.services.accounts import account, register_owner


def home(request):
    if request.user.is_authenticated:
        return redirect("studio" if hasattr(request.user, "calendar") else "mine")
    return render(request, "home.html")


def signin(request, key=None):
    calendar_url = None
    if key is not None:
        selection = {k: request.GET[k] for k in ("day", "slot") if k in request.GET}
        calendar_url = reverse("public", args=[key], query=selection)
    form = PhoneForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        user = account(form.cleaned_data["phone"])
        if user:
            login(request, user)
            return redirect(calendar_url or "home")
        form.add_error(
            "phone",
            "Номер не найден. Чтобы записаться впервые, откройте ссылку специалиста.",
        )
    return render(request, "auth.html", {"form": form, "calendar_url": calendar_url})


def register(request):
    if request.user.is_authenticated:
        return redirect("studio")
    form = Registration(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            user = register_owner(
                **form.contact(), business=form.cleaned_data["business"]
            )
        except ValidationError as e:
            form.add_error(None, e)
        else:
            login(request, user)
            return redirect("studio")
    return render(request, "auth.html", {"form": form, "register": True})


@require_POST
def signout(request):
    logout(request)
    return redirect("home")
