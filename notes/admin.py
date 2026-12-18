"""№25. Админ-панель — управление группами и стикерами."""

from django.contrib import admin
from .models import NoteGroup, StickyNote


class BoardAdmin(admin.ModelAdmin):
    """№29. В админ-панели действуют разрешения Django на модели."""

    def get_readonly_fields(self, request, obj=None):
        return ("owner",) if obj else ()


@admin.register(NoteGroup)
class NoteGroupAdmin(BoardAdmin):
    list_display = ("name", "owner", "accent_color", "position", "created_at")
    list_editable = ("position",)
    search_fields = ("name", "description")
    ordering = ("position", "name")


@admin.register(StickyNote)
class StickyNoteAdmin(BoardAdmin):
    list_display = (
        "title",
        "owner",
        "group",
        "color",
        "priority",
        "due_date",
        "is_pinned",
        "is_completed",
        "updated_at",
    )
    list_filter = ("group", "color", "priority", "is_pinned", "is_completed")
    search_fields = ("title", "content")
    list_editable = ("is_pinned", "is_completed")
