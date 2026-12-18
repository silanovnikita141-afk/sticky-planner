"""№19. Настройка URL и обработка запросов к доске, группам и стикерам."""

from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path
from . import views

app_name = "notes"

urlpatterns = [
    # №28. Регистрация, вход и выход
    path("register/", views.register, name="register"),
    path("login/", LoginView.as_view(
        template_name="notes/account.html", redirect_authenticated_user=True,
    ), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    # Главная доска стикеров и поиск
    path("", views.board_view, name="board"),
    # CRUD и быстрые действия для стикеров
    path("notes/new/", views.note_create, name="note_create"),
    path("notes/<int:pk>/", views.note_detail, name="note_detail"),
    path("notes/<int:pk>/edit/", views.note_update, name="note_update"),
    path("notes/<int:pk>/delete/", views.note_delete, name="note_delete"),
    path(
        "notes/<int:pk>/toggle/",
        views.note_toggle_complete,
        name="note_toggle_complete",
    ),
    path(
        "notes/<int:pk>/pin/",
        views.note_toggle_pin,
        name="note_toggle_pin",
    ),
    path(
        "notes/<int:pk>/move/",
        views.note_move_group,
        name="note_move_group",
    ),
    # CRUD для групп стикеров
    path("groups/", views.group_list, name="group_list"),
    path("groups/new/", views.group_create, name="group_create"),
    path("groups/<int:pk>/", views.group_detail, name="group_detail"),
    path("groups/<int:pk>/edit/", views.group_update, name="group_update"),
    path("groups/<int:pk>/delete/", views.group_delete, name="group_delete"),
]
