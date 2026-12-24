from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache

from agenda.forms import DAYS, Schedule
from agenda.queries import upcoming
from agenda.services.schedules import configure
from agenda.slots import Conflict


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


@never_cache
@login_required
def studio(request):
    cal = getattr(request.user, "calendar", None)
    if not cal or not cal.hours:
        return redirect("schedule")
    active = upcoming(cal)
    url = request.build_absolute_uri(reverse("public", args=[cal.key]))
    return render(
        request,
        "studio.html",
        {"cal": cal, "items": active, "url": url, "days": list(rows(cal.hours))},
    )
