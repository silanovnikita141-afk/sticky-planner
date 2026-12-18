"""Представления (views) для планировщика задач со стикерами."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import NoteGroupForm, StickyNoteForm
from .models import NoteGroup, StickyNote


# №28. Регистрация и автоматический вход на личную доску
def register(request):
    if request.user.is_authenticated:
        return redirect("notes:board")
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("notes:board")
    return render(request, "notes/account.html", {"form": form, "registering": True})


def _safe_redirect(request, fallback_url_name: str, **kwargs):
    """Безопасный редирект на параметр next (если он локальный) или на fallback."""
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect(fallback_url_name, **kwargs)


# region №20. Функциональные представления — доска, поиск и фильтры
@login_required
def board_view(request):
    """Главная страница: доска стикеров с группами, поиском и фильтрами."""
    notes_qs = request.user.sticky_notes.select_related("group").all()

    search_query = request.GET.get("q", "").strip()
    group_filter = request.GET.get("group", "").strip()
    color_filter = request.GET.get("color", "").strip()
    priority_filter = request.GET.get("priority", "").strip()
    status_filter = request.GET.get("status", "").strip()
    view_mode = request.GET.get("view", "grouped").strip()
    if view_mode not in ("grouped", "grid"):
        view_mode = "grouped"

    if search_query:
        notes_qs = notes_qs.filter(
            Q(title__icontains=search_query)
            | Q(content__icontains=search_query)
            | Q(group__name__icontains=search_query)
        )

    selected_group_id = None
    if group_filter == "none":
        notes_qs = notes_qs.filter(group__isnull=True)
    elif group_filter.isdigit():
        selected_group_id = int(group_filter)
        notes_qs = notes_qs.filter(group_id=selected_group_id)

    valid_colors = {choice[0] for choice in StickyNote.COLOR_CHOICES}
    if color_filter in valid_colors:
        notes_qs = notes_qs.filter(color=color_filter)
    else:
        color_filter = ""

    valid_priorities = {choice[0] for choice in StickyNote.PRIORITY_CHOICES}
    if priority_filter in valid_priorities:
        notes_qs = notes_qs.filter(priority=priority_filter)
    else:
        priority_filter = ""

    if status_filter == "active":
        notes_qs = notes_qs.filter(is_completed=False)
    elif status_filter == "completed":
        notes_qs = notes_qs.filter(is_completed=True)
    elif status_filter == "pinned":
        notes_qs = notes_qs.filter(is_pinned=True)
    else:
        status_filter = ""

    filtered_notes = list(notes_qs)

    groups = list(
        request.user.note_groups.annotate(
            total_notes=Count("notes"),
            active_notes=Count("notes", filter=Q(notes__is_completed=False)),
        )
    )

    # Распределяем отфильтрованные стикеры по группам для режима «По группам»
    notes_by_group = {}
    ungrouped_notes = []
    for note in filtered_notes:
        if note.group_id is None:
            ungrouped_notes.append(note)
        else:
            notes_by_group.setdefault(note.group_id, []).append(note)

    has_active_filters = bool(
        search_query or group_filter or color_filter or priority_filter or status_filter
    )

    grouped_sections = []
    for group in groups:
        group_notes = notes_by_group.get(group.id, [])
        # Показываем пустые группы, если нет активных фильтров (или выбрана эта группа)
        if group_notes or (not has_active_filters) or (selected_group_id == group.id):
            grouped_sections.append({"group": group, "notes": group_notes})

    all_notes_stats = request.user.sticky_notes.aggregate(
        total=Count("id"),
        active=Count("id", filter=Q(is_completed=False)),
        completed=Count("id", filter=Q(is_completed=True)),
        pinned=Count("id", filter=Q(is_pinned=True)),
    )

    # №22. Контекст для шаблона доски
    context = {
        "notes": filtered_notes,
        "groups": groups,
        "grouped_sections": grouped_sections,
        "ungrouped_notes": ungrouped_notes,
        "stats": all_notes_stats,
        "search_query": search_query,
        "group_filter": group_filter,
        "selected_group_id": selected_group_id,
        "color_filter": color_filter,
        "priority_filter": priority_filter,
        "status_filter": status_filter,
        "view_mode": view_mode,
        "has_active_filters": has_active_filters,
        "color_choices": StickyNote.COLOR_CHOICES,
        "priority_choices": StickyNote.PRIORITY_CHOICES,
    }
    return render(request, "notes/board.html", context)


# endregion


# region №24. CRUD стикеров — просмотр, создание, изменение и удаление
@login_required
def note_detail(request, pk: int):
    """Отдельная страница с подробной информацией об одном стикере."""
    note = get_object_or_404(request.user.sticky_notes.select_related("group"), pk=pk)
    all_groups = request.user.note_groups.all()
    return render(
        request,
        "notes/note_detail.html",
        {"note": note, "all_groups": all_groups},
    )


@login_required
def note_create(request):
    """Создание нового стикера."""
    note = StickyNote(owner=request.user)
    initial = {}
    group_param = request.GET.get("group", "").strip()
    if group_param.isdigit():
        group_obj = request.user.note_groups.filter(pk=int(group_param)).first()
        if group_obj:
            initial["group"] = group_obj

    if request.method == "POST":
        form = StickyNoteForm(request.POST, instance=note)
        if form.is_valid():
            note = form.save()
            messages.success(
                request, f"Стикер «{note.title}» успешно приклеен на доску."
            )
            return redirect("notes:note_detail", pk=note.pk)
    else:
        form = StickyNoteForm(instance=note, initial=initial)

    return render(
        request,
        "notes/note_form.html",
        {
            "form": form,
            "page_title": "Новый стикер",
            "submit_label": "Приклеить стикер",
            "is_edit": False,
        },
    )


@login_required
def note_update(request, pk: int):
    """Редактирование существующего стикера."""
    note = get_object_or_404(request.user.sticky_notes, pk=pk)
    if request.method == "POST":
        form = StickyNoteForm(request.POST, instance=note)
        if form.is_valid():
            note = form.save()
            messages.success(request, f"Стикер «{note.title}» обновлён.")
            return redirect("notes:note_detail", pk=note.pk)
    else:
        form = StickyNoteForm(instance=note)

    return render(
        request,
        "notes/note_form.html",
        {
            "form": form,
            "note": note,
            "page_title": f"Редактировать: {note.title}",
            "submit_label": "Сохранить изменения",
            "is_edit": True,
        },
    )


@login_required
def note_delete(request, pk: int):
    """Удаление стикера с подтверждением."""
    note = get_object_or_404(request.user.sticky_notes.select_related("group"), pk=pk)
    if request.method == "POST":
        title = note.title
        note.delete()
        messages.success(request, f"Стикер «{title}» удалён с доски.")
        return redirect("notes:board")

    return render(request, "notes/note_confirm_delete.html", {"note": note})


# endregion


# region №24. Быстрые действия — выполнение, закрепление и перенос
@login_required
@require_POST
def note_toggle_complete(request, pk: int):
    """Быстрое переключение статуса выполнения стикера."""
    note = get_object_or_404(request.user.sticky_notes, pk=pk)
    note.is_completed = not note.is_completed
    note.save(update_fields=["is_completed", "updated_at"])
    status_text = "отмечен как выполненный" if note.is_completed else "возвращён в работу"
    messages.info(request, f"Стикер «{note.title}» {status_text}.")
    return _safe_redirect(request, "notes:board")


@login_required
@require_POST
def note_toggle_pin(request, pk: int):
    """Быстрое закрепление или открепление стикера сверху."""
    note = get_object_or_404(request.user.sticky_notes, pk=pk)
    note.is_pinned = not note.is_pinned
    note.save(update_fields=["is_pinned", "updated_at"])
    pin_text = "закреплён сверху" if note.is_pinned else "откреплён"
    messages.info(request, f"Стикер «{note.title}» {pin_text}.")
    return _safe_redirect(request, "notes:board")


@login_required
@require_POST
def note_move_group(request, pk: int):
    """Перемещение стикера в другую группу (или снятие с группы)."""
    note = get_object_or_404(request.user.sticky_notes, pk=pk)
    group_id = request.POST.get("group_id", "").strip()

    if not group_id:
        note.group = None
        note.save(update_fields=["group", "updated_at"])
        messages.info(request, f"Стикер «{note.title}» перенесён в раздел «Без группы».")
    elif group_id.isdecimal():
        target_group = get_object_or_404(request.user.note_groups, pk=group_id)
        note.group = target_group
        note.save(update_fields=["group", "updated_at"])
        messages.success(
            request,
            f"Стикер «{note.title}» перемещён в группу «{target_group.name}».",
        )
    else:
        messages.error(request, "Выберите группу из списка.")
    return _safe_redirect(request, "notes:note_detail", pk=note.pk)


# endregion


# region №24. CRUD групп — список, просмотр, создание, изменение и удаление
@login_required
def group_list(request):
    """Список всех групп стикеров."""
    groups = request.user.note_groups.annotate(
        total_notes=Count("notes"),
        active_notes=Count("notes", filter=Q(notes__is_completed=False)),
        completed_notes=Count("notes", filter=Q(notes__is_completed=True)),
    )
    ungrouped_count = request.user.sticky_notes.filter(group__isnull=True).count()
    return render(
        request,
        "notes/group_list.html",
        {"groups": groups, "ungrouped_count": ungrouped_count},
    )


@login_required
def group_detail(request, pk: int):
    """Подробная страница группы со всеми её стикерами и локальным поиском."""
    group = get_object_or_404(request.user.note_groups, pk=pk)
    search_query = request.GET.get("q", "").strip()
    status_filter = request.GET.get("status", "").strip()

    notes_qs = group.notes.all()
    if search_query:
        notes_qs = notes_qs.filter(
            Q(title__icontains=search_query) | Q(content__icontains=search_query)
        )
    if status_filter == "active":
        notes_qs = notes_qs.filter(is_completed=False)
    elif status_filter == "completed":
        notes_qs = notes_qs.filter(is_completed=True)
    else:
        status_filter = ""

    return render(
        request,
        "notes/group_detail.html",
        {
            "group": group,
            "notes": notes_qs,
            "all_groups": request.user.note_groups.all(),
            "search_query": search_query,
            "status_filter": status_filter,
        },
    )


@login_required
def group_create(request):
    """Создание новой группы стикеров."""
    group = NoteGroup(owner=request.user)
    if request.method == "POST":
        form = NoteGroupForm(request.POST, instance=group)
        if form.is_valid():
            group = form.save()
            messages.success(request, f"Группа «{group.name}» создана.")
            return redirect("notes:group_detail", pk=group.pk)
    else:
        form = NoteGroupForm(instance=group)

    return render(
        request,
        "notes/group_form.html",
        {
            "form": form,
            "page_title": "Новая группа стикеров",
            "submit_label": "Создать группу",
            "is_edit": False,
        },
    )


@login_required
def group_update(request, pk: int):
    """Редактирование / переименование группы."""
    group = get_object_or_404(request.user.note_groups, pk=pk)
    if request.method == "POST":
        form = NoteGroupForm(request.POST, instance=group)
        if form.is_valid():
            group = form.save()
            messages.success(request, f"Группа «{group.name}» обновлена.")
            return redirect("notes:group_detail", pk=group.pk)
    else:
        form = NoteGroupForm(instance=group)

    return render(
        request,
        "notes/group_form.html",
        {
            "form": form,
            "group": group,
            "page_title": f"Редактировать группу: {group.name}",
            "submit_label": "Сохранить изменения",
            "is_edit": True,
        },
    )


@login_required
def group_delete(request, pk: int):
    """Удаление группы (стикеры остаются на доске без группы)."""
    group = get_object_or_404(request.user.note_groups, pk=pk)
    notes_count = group.notes.count()
    if request.method == "POST":
        name = group.name
        group.delete()
        messages.success(
            request,
            f"Группа «{name}» удалена. Стикеры из неё перенесены в раздел «Без группы».",
        )
        return redirect("notes:group_list")

    return render(
        request,
        "notes/group_confirm_delete.html",
        {"group": group, "notes_count": notes_count},
    )
# endregion
