# Generated initial migration for notes app

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="NoteGroup",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "name",
                    models.CharField(
                        max_length=80,
                        unique=True,
                        verbose_name="Название группы",
                    ),
                ),
                (
                    "description",
                    models.TextField(
                        blank=True,
                        max_length=300,
                        verbose_name="Описание",
                    ),
                ),
                (
                    "accent_color",
                    models.CharField(
                        choices=[
                            ("amber", "Янтарный"),
                            ("coral", "Коралловый"),
                            ("mint", "Мятный"),
                            ("sky", "Небесный"),
                            ("lavender", "Лавандовый"),
                            ("slate", "Графитовый"),
                        ],
                        default="amber",
                        max_length=20,
                        verbose_name="Цвет акцента",
                    ),
                ),
                (
                    "position",
                    models.PositiveIntegerField(
                        default=0,
                        verbose_name="Порядок отображения",
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True,
                        verbose_name="Создана",
                    ),
                ),
            ],
            options={
                "verbose_name": "Группа стикеров",
                "verbose_name_plural": "Группы стикеров",
                "ordering": ["position", "name"],
            },
        ),
        migrations.CreateModel(
            name="StickyNote",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "title",
                    models.CharField(
                        max_length=120,
                        verbose_name="Заголовок",
                    ),
                ),
                (
                    "content",
                    models.TextField(
                        max_length=2000,
                        verbose_name="Текст задачи",
                    ),
                ),
                (
                    "color",
                    models.CharField(
                        choices=[
                            ("yellow", "Солнечный жёлтый"),
                            ("pink", "Нежно-розовый"),
                            ("mint", "Свежая мята"),
                            ("blue", "Небесно-голубой"),
                            ("lavender", "Лавандовый"),
                            ("peach", "Персиковый"),
                        ],
                        default="yellow",
                        max_length=20,
                        verbose_name="Цвет листика",
                    ),
                ),
                (
                    "priority",
                    models.CharField(
                        choices=[
                            ("low", "Низкий"),
                            ("medium", "Средний"),
                            ("high", "Высокий"),
                        ],
                        default="medium",
                        max_length=10,
                        verbose_name="Приоритет",
                    ),
                ),
                (
                    "due_date",
                    models.DateField(
                        blank=True,
                        null=True,
                        verbose_name="Срок выполнения",
                    ),
                ),
                (
                    "is_pinned",
                    models.BooleanField(
                        default=False,
                        verbose_name="Закреплён",
                    ),
                ),
                (
                    "is_completed",
                    models.BooleanField(
                        default=False,
                        verbose_name="Выполнено",
                    ),
                ),
                (
                    "created_at",
                    models.DateTimeField(
                        auto_now_add=True,
                        verbose_name="Создан",
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(
                        auto_now=True,
                        verbose_name="Обновлён",
                    ),
                ),
                (
                    "group",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="notes",
                        to="notes.notegroup",
                        verbose_name="Группа",
                    ),
                ),
            ],
            options={
                "verbose_name": "Стикер",
                "verbose_name_plural": "Стикеры",
                "ordering": ["-is_pinned", "is_completed", "-updated_at"],
            },
        ),
    ]
