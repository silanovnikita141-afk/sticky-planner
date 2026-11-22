"""Автоматические тесты для планировщика задач со стикерами."""

from datetime import timedelta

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
        self.group_study = NoteGroup.objects.create(name="Учёба", position=1)
        self.group_home = NoteGroup.objects.create(name="Дом", position=2)
        self.note = StickyNote.objects.create(
            title="Купить молоко",
            content="Зайти в магазин после пары и взять молоко и хлеб.",
            group=self.group_home,
            color="pink",
            priority="medium",
        )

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
