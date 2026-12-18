"""№26. Создание и обработка форм групп и стикеров."""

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

    # №27. Валидация названия и порядка группы
    def clean_name(self):
        name = (self.cleaned_data.get("name") or "").strip()
        if len(name) < 2:
            raise forms.ValidationError(
                "Название группы должно содержать не менее 2 символов."
            )

        # SQLite сравнивает кириллицу с учётом регистра даже при iexact.
        names = NoteGroup.objects.filter(owner_id=self.instance.owner_id).values_list("name", flat=True)
        if self.instance.pk:
            names = names.exclude(pk=self.instance.pk)
        folded_name = name.casefold()
        if any(existing.casefold() == folded_name for existing in names.iterator()):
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
                attrs={"class": "form-input", "placeholder": "ДД/ММ/ГГГГ"},
                format="%d/%m/%Y",
            ),
            "is_pinned": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
            "is_completed": forms.CheckboxInput(attrs={"class": "form-checkbox"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["group"].queryset = NoteGroup.objects.filter(owner_id=self.instance.owner_id)
        self.fields["group"].empty_label = "— Без группы (на общей доске) —"
        self.fields["due_date"].input_formats = ["%d/%m/%Y", "%Y-%m-%d"]

    # №27. Валидация заголовка, текста и срока выполнения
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
