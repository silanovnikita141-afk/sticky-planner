"""Перенос прежней общей доски на выбранный аккаунт."""

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from notes.models import NoteGroup, StickyNote


class Command(BaseCommand):
    help = "Передаёт группы и стикеры без владельца указанному пользователю."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Логин владельца доски")

    @transaction.atomic
    def handle(self, *args, **options):
        owner = get_user_model().objects.filter(username=options["username"]).first()
        if owner is None:
            raise CommandError("Пользователь не найден.")
        groups = NoteGroup.objects.filter(owner=None)
        names = {name.casefold() for name in owner.note_groups.values_list("name", flat=True)}
        for name in groups.values_list("name", flat=True):
            if name.casefold() in names:
                raise CommandError(f"Переименуйте группу «{name}» на личной доске и повторите перенос.")
        group_count = groups.update(owner=owner)
        note_count = StickyNote.objects.filter(owner=None).update(owner=owner)
        self.stdout.write(f"Перенесено групп: {group_count}, стикеров: {note_count}.")
