"""Формы с серверной валидацией для стикеров и групп."""

from django import forms
from django.utils import timezone

from .models import NoteGroup, StickyNote


class NoteGroupForm(forms.ModelForm):
    """Форма создания и редактирования группы стикеров."""

    class Meta:
        model = NoteGroup
        fields = ["name", "description", "accent_color", "position"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "placeholder": "Например: Учёба, Работа, Покупки, Идеи",
                    "class": "form-input",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Короткое пояснение, какие стикеры хранятся в этой группе...",
                    "class": "form-textarea",
                }
            ),
            "accent_color": forms.Select(attrs={"class": "form-select"}),
            "position": forms.NumberInput(
                attrs={"min": 0, "max": 999, "class": "form-input"}
            ),
        }

    def clean_name(self):
        name = (self.cleaned_data.get("name") or "").strip()
        if len(name) < 2:
            raise forms.ValidationError(
                "Название группы должно содержать не менее 2 символов."
            )

        duplicate_qs = NoteGroup.objects.filter(name__iexact=name)
        if self.instance.pk:
            duplicate_qs = duplicate_qs.exclude(pk=self.instance.pk)
        if duplicate_qs.exists():
            raise forms.ValidationError(
                "Группа с таким названием уже существует. Придумайте другое имя."
            )
        return name

    def clean_position(self):
        position = self.cleaned_data.get("position")
        if position is None:
            return 0
        if position > 999:
            raise forms.ValidationError(
                "Порядок отображения не может быть больше 999."
            )
        return position


class StickyNoteForm(forms.ModelForm):
    """Форма создания и редактирования стикера-задачи."""

    class Meta:
        model = StickyNote
        fields = [
            "title",
            "content",
            "group",
            "color",
            "priority",
            "due_date",
            "is_pinned",
            "is_completed",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "Короткий заголовок стикера...",
                    "class": "form-input",
                }
            ),
            "content": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": "Опишите задачу, список шагов или заметку...",
                    "class": "form-textarea",
                }
            ),
            "group": forms.Select(attrs={"class": "form-select"}),
            "color": forms.Select(attrs={"class": "form-select"}),
            "priority": forms.Select(attrs={"class": "form-select"}),
            "due_date": forms.DateInput(
                attrs={"type": "date", "class": "form-input"},
                format="%Y-%m-%d",
            ),
            "is_pinned": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            "is_completed": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["group"].empty_label = "— Без группы (на общей доске) —"
        self.fields["due_date"].input_formats = ["%Y-%m-%d"]

    def clean_title(self):
        title = (self.cleaned_data.get("title") or "").strip()
        if len(title) < 3:
            raise forms.ValidationError(
                "Заголовок стикера должен содержать минимум 3 символа."
            )
        return title

    def clean_content(self):
        content = (self.cleaned_data.get("content") or "").strip()
        if len(content) < 5:
            raise forms.ValidationError(
                "Текст задачи слишком короткий — напишите хотя бы 5 символов."
            )
        return content

    def clean(self):
        cleaned_data = super().clean()
        title = cleaned_data.get("title")
        content = cleaned_data.get("content")
        due_date = cleaned_data.get("due_date")
        is_completed = cleaned_data.get("is_completed")

        if title and content and title.lower() == content.lower():
            self.add_error(
                "content",
                "Текст стикера полностью повторяет заголовок. Добавьте полезные подробности.",
            )

        if due_date and not is_completed:
            today = timezone.localdate()
            original_due = self.instance.due_date if self.instance.pk else None
            if due_date < today and due_date != original_due:
                self.add_error(
                    "due_date",
                    "Срок выполнения для активной задачи не может быть в прошлом.",
                )

        return cleaned_data
