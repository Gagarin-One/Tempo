from django.urls import path

from agenda.views import accounts, clients, studio

from .health import health

urlpatterns = [
    path("", accounts.home, name="home"),
    path("health/", health),
    path("register/", accounts.register, name="register"),
    path("c/<uuid:key>/login/", accounts.signin, name="calendar_login"),
    path("login/", accounts.signin, name="login"),
    path("logout/", accounts.signout, name="logout"),
    path("studio/", studio.studio, name="studio"),
    path("schedule/", studio.schedule, name="schedule"),
    path("c/<uuid:key>/", clients.public, name="public"),
    path("mine/", clients.mine, name="mine"),
    path("cancel/<uuid:key>/", clients.cancel_view, name="cancel"),
]
