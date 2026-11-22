"""Регистрация моделей в административной панели Django."""

from django.contrib import admin
from .models import NoteGroup, StickyNote


@admin.register(NoteGroup)
class NoteGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "accent_color", "position", "created_at")
    list_editable = ("position",)
    search_fields = ("name", "description")
    ordering = ("position", "name")


@admin.register(StickyNote)
class StickyNoteAdmin(admin.ModelAdmin):
    list_display = (
        "title",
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
