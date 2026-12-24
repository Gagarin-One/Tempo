from datetime import datetime

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import connection, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import DAYS, Identity, PhoneForm, Registration, Schedule
from .models import Booking, Calendar
from .services import Conflict, available, cancel, configure, reserve


def health(request):
    with connection.cursor() as c:
        c.execute("SELECT 1")
    return JsonResponse({"ready": True})


def home(request):
    if request.user.is_authenticated:
        return redirect("studio" if hasattr(request.user, "calendar") else "mine")
    return render(request, "home.html")


def signin(request):
    form = PhoneForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        user = form.account()
        if user:
            login(request, user)
            return redirect("home")
        form.add_error(
            "phone",
            "Номер не найден. Чтобы записаться впервые, откройте ссылку специалиста.",
        )
    return render(request, "auth.html", {"form": form})


def register(request):
    if request.user.is_authenticated:
        return redirect("studio")
    form = Registration(request.POST if request.method == "POST" else None)
    if form.is_valid():
        try:
            with transaction.atomic():
                user = form.identify()
                Calendar.objects.get_or_create(
                    owner=user, defaults={"business": form.cleaned_data["business"]}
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


def clock(value):
    return f"{value // 60:02}:{value % 60:02}"


def rows(hours, data=None):
    for i, name in enumerate(DAYS):
        k = str(i)
        a, b = hours.get(k, [540, 1080])
        yield {
            "i": k,
            "name": name,
            "enabled": k in hours if data is None else k in data.getlist("days"),
            "begin": clock(a) if data is None else data.get("from" + k, "09:00"),
            "end": clock(b) if data is None else data.get("to" + k, "18:00"),
        }


@login_required
def schedule(request):
    cal = getattr(request.user, "calendar", None)
    post = request.POST if request.method == "POST" else None
    form = Schedule(
        post,
        initial={
            "business": cal.business if cal else "",
            "mode": "group" if cal and cal.capacity > 1 else "solo",
            "capacity": cal.capacity if cal and cal.capacity > 1 else 6,
        },
    )
    if form.is_valid():
        d = form.cleaned_data
        try:
            configure(request.user, d["business"], d["hours"], d["capacity"])
        except Conflict as e:
            form.add_error(None, str(e))
        else:
            messages.success(
                request, "Расписание сохранено. Ссылку можно отправить клиентам."
            )
            return redirect("studio")
    hours = cal.hours if cal and cal.hours else {str(i): [540, 1080] for i in range(5)}
    return render(
        request,
        "schedule.html",
        {"cal": cal, "form": form, "days": list(rows(hours, post))},
    )


@login_required
def studio(request):
    cal = getattr(request.user, "calendar", None)
    if not cal or not cal.hours:
        return redirect("schedule")
    active = (
        cal.booking_set.filter(start__gt=timezone.now(), cancelled=None)
        .select_related("client")
        .order_by("start", "created")
    )
    url = request.build_absolute_uri(reverse("public", args=[cal.key]))
    return render(
        request,
        "studio.html",
        {"cal": cal, "items": active, "url": url, "days": list(rows(cal.hours))},
    )


def public(request, key):
    cal = get_object_or_404(Calendar.objects.select_related("owner"), key=key)
    if not cal.hours:
        from django.http import Http404

        raise Http404
    post = request.POST if request.method == "POST" else None
    form = None if request.user.is_authenticated else Identity(post)
    error = None
    if post is not None and (form is None or form.is_valid()):
        try:
            try:
                start = timezone.make_aware(
                    datetime.strptime(post.get("slot", ""), "%Y-%m-%dT%H:%M")
                )
            except ValueError:
                raise Conflict("Укажите дату и время.") from None
            with transaction.atomic():
                client = request.user if form is None else form.identify()
                reserve(key, client, start)
        except (Conflict, ValidationError) as e:
            error = str(e) if isinstance(e, Conflict) else e.messages[0]
        else:
            if form is not None:
                login(request, client)
            messages.success(
                request, f"Вы записаны · {cal.title} · {start:%d.%m в %H:%M}"
            )
            return redirect("mine")
    days = list(available(cal))
    selected = request.GET.get("day")
    if post is not None:
        selected = post.get("slot", "")[:10]
    day, slots = next(
        ((d, s) for d, s in days if d.isoformat() == selected),
        days[0] if days else (None, []),
    )
    return render(
        request,
        "public.html",
        {
            "cal": cal,
            "days": days,
            "day": day,
            "slots": slots,
            "error": error,
            "form": form,
            "selected": post.get("slot") if post else "",
        },
    )


@login_required
def mine(request):
    items = (
        Booking.objects.filter(client=request.user)
        .select_related("calendar__owner")
        .order_by("start")
    )
    now = timezone.now()
    return render(
        request,
        "mine.html",
        {
            "items": items.filter(start__gt=now, cancelled=None),
            "history": items.exclude(start__gt=now, cancelled=None).reverse(),
        },
    )


@login_required
@require_POST
def cancel_view(request, key):
    try:
        cancel(request.user, key)
    except Conflict as e:
        messages.error(request, str(e))
    else:
        messages.success(request, "Запись отменена. Место снова доступно.")
    return redirect("mine")
