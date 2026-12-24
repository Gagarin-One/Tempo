from django.urls import path

from agenda import views

urlpatterns = [
    path("", views.home, name="home"),
    path("health/", views.health),
    path("register/", views.register, name="register"),
    path("login/", views.signin, name="login"),
    path("logout/", views.signout, name="logout"),
    path("studio/", views.studio, name="studio"),
    path("schedule/", views.schedule, name="schedule"),
    path("c/<uuid:key>/", views.public, name="public"),
    path("mine/", views.mine, name="mine"),
    path("cancel/<uuid:key>/", views.cancel_view, name="cancel"),
]
