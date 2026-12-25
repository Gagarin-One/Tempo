from datetime import datetime

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from agenda.forms import Identity
from agenda.models import Calendar
from agenda.queries import appointments, available
from agenda.services.bookings import book_guest, cancel, reserve
from agenda.slots import Conflict


def parse_slot(value):
    try:
        return timezone.make_aware(datetime.strptime(value, "%Y-%m-%dT%H:%M"))
    except ValueError:
        raise Conflict("Укажите дату и время.") from None


@never_cache
def public(request, key):
    cal = get_object_or_404(Calendar.objects.select_related("owner"), key=key)
    if not cal.hours:
        raise Http404
    post = request.POST if request.method == "POST" else None
    form = None if request.user.is_authenticated else Identity(post)
    error = None
    if post is not None and (form is None or form.is_valid()):
        try:
            start = parse_slot(post.get("slot", ""))
            if form is None:
                client = request.user
                reserve(key, client, start)
            else:
                client = book_guest(key, start, **form.contact()).client
        except (Conflict, ValidationError) as e:
            error = str(e) if isinstance(e, Conflict) else e.messages[0]
        else:
            if form is not None:
                login(request, client)
            messages.success(
                request, f"Вы записаны · {cal.title} · {start:%d.%m в %H:%M}"
            )
            return redirect("mine")
    days = list(available(cal, request.user if request.user.is_authenticated else None))
    selected_slot = (post if post is not None else request.GET).get("slot", "")
    selected = request.GET.get("day")
    if post is not None:
        selected = selected_slot[:10]
    day, slots = next(
        ((d, s) for d, s in days if d.isoformat() == selected),
        days[0] if days else (None, []),
    )
    if selected_slot and not any(
        t.strftime("%Y-%m-%dT%H:%M") == selected_slot for t, _ in slots
    ):
        selected_slot = ""
        if post is None and day:
            error = "Выбранное время уже недоступно. Выберите другой час."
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
            "selected": selected_slot,
        },
    )


@never_cache
@login_required
def mine(request):
    items, history = appointments(request.user)
    return render(request, "mine.html", {"items": items, "history": history})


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
