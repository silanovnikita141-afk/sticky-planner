"""№23. Модели данных — группы, стикеры и связь между ними."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.urls import reverse
from django.utils import timezone


class NoteGroup(models.Model):
    """Группа (колонка / категория), в которую можно складывать стикеры."""

    ACCENT_CHOICES = [
        ("amber", "Янтарный"),
        ("coral", "Коралловый"),
        ("mint", "Мятный"),
        ("sky", "Небесный"),
        ("lavender", "Лавандовый"),
        ("slate", "Графитовый"),
    ]

    # №29. Пустой владелец возможен у записей старой общей доски.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True,
        related_name="note_groups", verbose_name="Владелец",
    )
    name = models.CharField("Название группы", max_length=80)
    description = models.TextField("Описание", max_length=300, blank=True)
    accent_color = models.CharField(
        "Цвет акцента",
        max_length=20,
        choices=ACCENT_CHOICES,
        default="amber",
    )
    position = models.PositiveIntegerField("Порядок отображения", default=0)
    created_at = models.DateTimeField("Создана", auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["owner", "name"], name="unique_group_per_owner"),
        ]
        ordering = ["position", "name"]
        verbose_name = "Группа стикеров"
        verbose_name_plural = "Группы стикеров"

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("notes:group_detail", kwargs={"pk": self.pk})


class StickyNote(models.Model):
    """Стикер (листик-задача), приклеенный на доску или в группу."""

    COLOR_CHOICES = [
        ("yellow", "Солнечный жёлтый"),
        ("pink", "Нежно-розовый"),
        ("mint", "Свежая мята"),
        ("blue", "Небесно-голубой"),
        ("lavender", "Лавандовый"),
        ("peach", "Персиковый"),
    ]

    PRIORITY_CHOICES = [
        ("low", "Низкий"),
        ("medium", "Средний"),
        ("high", "Высокий"),
    ]

    # №29. Пустой владелец возможен у записей старой общей доски.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True,
        related_name="sticky_notes", verbose_name="Владелец",
    )
    title = models.CharField("Заголовок", max_length=120)
    content = models.TextField("Текст задачи", max_length=2000)
    group = models.ForeignKey(
        NoteGroup,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="notes",
        verbose_name="Группа",
    )
    color = models.CharField(
        "Цвет листика",
        max_length=20,
        choices=COLOR_CHOICES,
        default="yellow",
    )
    priority = models.CharField(
        "Приоритет",
        max_length=10,
        choices=PRIORITY_CHOICES,
        default="medium",
    )
    due_date = models.DateField("Срок выполнения", null=True, blank=True)
    is_pinned = models.BooleanField("Закреплён", default=False)
    is_completed = models.BooleanField("Выполнено", default=False)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлён", auto_now=True)

    class Meta:
        ordering = ["-is_pinned", "is_completed", "-updated_at"]
        verbose_name = "Стикер"
        verbose_name_plural = "Стикеры"

    def __str__(self) -> str:
        return self.title

    def get_absolute_url(self) -> str:
        return reverse("notes:note_detail", kwargs={"pk": self.pk})

    def clean(self):
        super().clean()
        if self.group_id and self.group.owner_id != self.owner_id:
            raise ValidationError({"group": "Выберите группу владельца стикера."})

    @property
    def is_overdue(self) -> bool:
        """Возвращает True, если срок выполнения прошёл, а задача не завершена."""
        return bool(
            self.due_date
            and not self.is_completed
            and self.due_date < timezone.localdate()
        )
