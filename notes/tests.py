"""Автоматические тесты для планировщика задач со стикерами."""

from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import NoteGroupForm, StickyNoteForm
from .models import NoteGroup, StickyNote


class StickyPlannerModelTests(TestCase):
    """Тесты связанных моделей NoteGroup и StickyNote."""

    def test_group_and_note_relation(self):
        group = NoteGroup.objects.create(name="Учёба", accent_color="sky")
        note = StickyNote.objects.create(
            title="Сдать лабораторную",
            content="Подготовить отчёт и загрузить код в репозиторий.",
            group=group,
            color="yellow",
            priority="high",
        )
        self.assertEqual(group.notes.count(), 1)
        self.assertEqual(note.group, group)

        # При удалении группы стикер остаётся на доске с group=None
        group.delete()
        note.refresh_from_db()
        self.assertIsNone(note.group)


class FormValidationTests(TestCase):
    """Тесты серверной валидации форм."""

    def test_note_form_rejects_short_title_and_content(self):
        form = StickyNoteForm(
            data={
                "title": "Аб",
                "content": "Ок",
                "color": "yellow",
                "priority": "medium",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)
        self.assertIn("content", form.errors)

    def test_note_form_rejects_past_due_date_for_active_task(self):
        yesterday = timezone.localdate() - timedelta(days=1)
        form = StickyNoteForm(
            data={
                "title": "Проверка срока",
                "content": "Текст задачи достаточной длины.",
                "color": "mint",
                "priority": "high",
                "due_date": yesterday.isoformat(),
                "is_completed": False,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("due_date", form.errors)

    def test_group_form_rejects_case_insensitive_duplicate(self):
        NoteGroup.objects.create(name="Работа")
        form = NoteGroupForm(
            data={
                "name": "работа",
                "description": "Дубликат в другом регистре",
                "accent_color": "amber",
                "position": 1,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("name", form.errors)


class StickyPlannerViewsTests(TestCase):
    """Тесты CRUD, поиска, фильтрации и перемещения стикеров."""

    def setUp(self):
        self.user = get_user_model().objects.create_user("anna")
        self.client.force_login(self.user)
        self.group_study = self.user.note_groups.create(name="Учёба", position=1)
        self.group_home = self.user.note_groups.create(name="Дом", position=2)
        self.note = self.user.sticky_notes.create(
            title="Купить молоко",
            content="Зайти в магазин после пары и взять молоко и хлеб.",
            group=self.group_home,
            color="pink",
            priority="medium",
        )

    def test_other_board_is_private(self):
        other = get_user_model().objects.create_user("ivan")
        self.client.force_login(other)
        board = self.client.get(reverse("notes:board"))
        self.assertNotContains(board, self.note.title)
        self.assertEqual(board.context["stats"]["total"], 0)
        self.assertNotContains(self.client.get(reverse("notes:group_list")), self.group_home.name)
        for action in ("note_detail", "note_update", "note_delete", "note_toggle_pin",
                       "note_toggle_complete", "note_move_group", "group_detail",
                       "group_update", "group_delete"):
            with self.subTest(action=action):
                obj = self.note if action.startswith("note") else self.group_home
                url = reverse("notes:" + action, args=[obj.pk])
                self.assertEqual(self.client.post(url).status_code, 404)
                if action.endswith(("detail", "update", "delete")):
                    self.assertEqual(self.client.get(url).status_code, 404)

    def test_groups_are_scoped_to_owner(self):
        other = get_user_model().objects.create_user("ivan")
        self.client.force_login(other)
        response = self.client.post(reverse("notes:group_create"), {
            "name": self.group_home.name, "position": 1, "accent_color": "sky",
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(other.note_groups.filter(name=self.group_home.name).exists())
        response = self.client.post(reverse("notes:note_create"), {
            "title": "Свой стикер", "content": "Описание задачи", "color": "mint",
            "priority": "high", "group": self.group_home.pk,
        })
        self.assertIn("group", response.context["form"].errors)
        self.assertFalse(other.sticky_notes.exists())
        note = other.sticky_notes.create(title="Тест", content="Стикер без группы")
        move = reverse("notes:note_move_group", args=[note.pk])
        self.assertEqual(self.client.post(move, {"group_id": self.group_home.pk}).status_code, 404)
        note.refresh_from_db()
        self.assertIsNone(note.group_id)

    def test_board_and_search(self):
        response = self.client.get(reverse("notes:board"), {"q": "молоко"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Купить молоко")

        empty_response = self.client.get(reverse("notes:board"), {"q": "несуществующее"})
        self.assertEqual(empty_response.status_code, 200)
        self.assertNotContains(empty_response, "Купить молоко")

    def test_note_crud_flow(self):
        # Создание
        create_url = reverse("notes:note_create")
        response = self.client.post(
            create_url,
            {
                "title": "Написать тесты",
                "content": "Проверить создание, редактирование и удаление стикеров.",
                "group": self.group_study.pk,
                "color": "mint",
                "priority": "high",
            },
        )
        self.assertEqual(response.status_code, 302)
        created_note = StickyNote.objects.get(title="Написать тесты")
        self.assertEqual(created_note.owner, self.user)

        # Просмотр деталей
        detail_response = self.client.get(
            reverse("notes:note_detail", kwargs={"pk": created_note.pk})
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertContains(detail_response, "Написать тесты")

        # Редактирование
        update_response = self.client.post(
            reverse("notes:note_update", kwargs={"pk": created_note.pk}),
            {
                "title": "Написать все тесты",
                "content": "Проверить создание, редактирование, поиск и удаление.",
                "group": self.group_study.pk,
                "color": "blue",
                "priority": "high",
            },
        )
        self.assertEqual(update_response.status_code, 302)
        created_note.refresh_from_db()
        self.assertEqual(created_note.title, "Написать все тесты")

        # Удаление
        delete_response = self.client.post(
            reverse("notes:note_delete", kwargs={"pk": created_note.pk})
        )
        self.assertEqual(delete_response.status_code, 302)
        self.assertFalse(StickyNote.objects.filter(pk=created_note.pk).exists())

    def test_deadline_day_before_month(self):
        edit_url = reverse("notes:note_update", args=[self.note.pk])
        response = self.client.post(edit_url, {
            "title": self.note.title,
            "content": self.note.content,
            "priority": self.note.priority,
            "color": self.note.color,
            "due_date": "05/09/2099",
        })
        self.assertEqual(response.status_code, 302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.due_date, date(2099, 9, 5))
        self.assertContains(self.client.get(edit_url), 'value="05/09/2099"')
        self.assertContains(self.client.get(reverse("notes:board")), "05/09/2099")
        self.assertContains(self.client.get(self.note.get_absolute_url()), "05/09/2099")

    def test_move_note_between_groups(self):
        response = self.client.post(
            reverse("notes:note_move_group", kwargs={"pk": self.note.pk}),
            {"group_id": self.group_study.pk},
        )
        self.assertEqual(response.status_code, 302)
        self.note.refresh_from_db()
        self.assertEqual(self.note.group, self.group_study)

    def test_toggle_complete_and_pin(self):
        self.client.post(
            reverse("notes:note_toggle_complete", kwargs={"pk": self.note.pk})
        )
        self.client.post(
            reverse("notes:note_toggle_pin", kwargs={"pk": self.note.pk})
        )
        self.note.refresh_from_db()
        self.assertTrue(self.note.is_completed)
        self.assertTrue(self.note.is_pinned)


class AccountTests(TestCase):
    def test_register_logout_and_login(self):
        board = reverse("notes:board")
        login = reverse("notes:login")
        self.assertRedirects(self.client.get(board), login + "?next=/")
        password = "test-only-Q84!mango"
        credentials = {"username": "anna", "password": password}
        response = self.client.post(reverse("notes:register"), {
            "username": "anna", "password1": password, "password2": password,
        })
        self.assertRedirects(response, board)
        self.assertContains(self.client.get(board), "Выйти")
        self.assertFalse(get_user_model().objects.get(username="anna").is_staff)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
        self.assertRedirects(self.client.post(reverse("notes:logout")), login)
        self.assertRedirects(self.client.get(board), login + "?next=/")
        self.assertRedirects(self.client.post(login, credentials), board)

    def test_legacy_board_requires_explicit_transfer(self):
        group = NoteGroup.objects.create(name="Старая группа")
        note = StickyNote.objects.create(title="Старая запись", group=group)
        user = get_user_model().objects.create_user("anna")
        self.client.force_login(user)
        self.assertNotContains(self.client.get(reverse("notes:board")), note.title)
        call_command("transfer_board", username=user.username)
        self.assertEqual(user.sticky_notes.get().group, user.note_groups.get())
        self.assertContains(self.client.get(reverse("notes:board")), note.title)
