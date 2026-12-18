"""Management-команда для наполнения базы стартовыми группами и стикерами."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from notes.models import NoteGroup, StickyNote


class Command(BaseCommand):
    help = "Заполняет базу данных примерами групп и стикеров для демонстрации."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True, help="Логин владельца доски")

    def handle(self, *args, **options):
        owner = get_user_model().objects.filter(username=options["username"]).first()
        if owner is None:
            raise CommandError("Сначала зарегистрируйте пользователя на сайте.")
        today = timezone.localdate()

        groups_data = [
            {
                "name": "Учёба",
                "description": "Лабораторные работы, дедлайны и подготовка к защите.",
                "accent_color": "sky",
                "position": 1,
            },
            {
                "name": "Проект на Django",
                "description": "Задачи по разработке и проверке веб-приложения.",
                "accent_color": "mint",
                "position": 2,
            },
            {
                "name": "Личное и покупки",
                "description": "Бытовые дела, список покупок и напоминания.",
                "accent_color": "amber",
                "position": 3,
            },
            {
                "name": "Идеи",
                "description": "Мысли на будущее и улучшения для следующих версий.",
                "accent_color": "lavender",
                "position": 4,
            },
        ]

        groups_map = {}
        created_groups = 0
        for item in groups_data:
            group, created = NoteGroup.objects.get_or_create(
                owner=owner,
                name=item["name"],
                defaults={
                    "description": item["description"],
                    "accent_color": item["accent_color"],
                    "position": item["position"],
                },
            )
            groups_map[group.name] = group
            if created:
                created_groups += 1

        notes_data = [
            {
                "title": "Подготовить защиту проекта",
                "content": "Проверить запуск по README, продумать демонстрацию CRUD, поиска и валидации форм.",
                "group": groups_map["Учёба"],
                "color": "yellow",
                "priority": "high",
                "due_date": today + timedelta(days=3),
                "is_pinned": True,
                "is_completed": False,
            },
            {
                "title": "Повторить ORM-запросы Django",
                "content": "Освежить в памяти select_related, annotate, Q-объекты и работу миграций.",
                "group": groups_map["Учёба"],
                "color": "blue",
                "priority": "medium",
                "due_date": today + timedelta(days=5),
                "is_pinned": False,
                "is_completed": False,
            },
            {
                "title": "Проверить валидацию форм",
                "content": "Попробовать отправить пустой заголовок, короткий текст и дату в прошлом — убедиться, что ошибки видны.",
                "group": groups_map["Проект на Django"],
                "color": "mint",
                "priority": "high",
                "due_date": today + timedelta(days=1),
                "is_pinned": True,
                "is_completed": False,
            },
            {
                "title": "Запустить автотесты",
                "content": "Выполнить python manage.py test и проверить, что все сценарии проходят без ошибок.",
                "group": groups_map["Проект на Django"],
                "color": "peach",
                "priority": "medium",
                "due_date": today + timedelta(days=2),
                "is_pinned": False,
                "is_completed": True,
            },
            {
                "title": "Купить стикеры и маркеры",
                "content": "Жёлтые и розовые клейкие листики 76×76 мм, чёрный тонкий линер и блокнот в точку.",
                "group": groups_map["Личное и покупки"],
                "color": "pink",
                "priority": "low",
                "due_date": today + timedelta(days=4),
                "is_pinned": False,
                "is_completed": False,
            },
            {
                "title": "Добавить экспорт задач в CSV",
                "content": "Хорошая идея для небольшого улучшения на защите: выгружать текущие стикеры в таблицу.",
                "group": groups_map["Идеи"],
                "color": "lavender",
                "priority": "low",
                "due_date": None,
                "is_pinned": False,
                "is_completed": False,
            },
            {
                "title": "Быстрая заметка на общей доске",
                "content": "Этот стикер не привязан к группе — его можно в любой момент перенести в нужную колонку.",
                "group": None,
                "color": "yellow",
                "priority": "medium",
                "due_date": None,
                "is_pinned": False,
                "is_completed": False,
            },
        ]

        created_notes = 0
        for item in notes_data:
            _, created = StickyNote.objects.get_or_create(
                owner=owner,
                title=item["title"],
                defaults=item,
            )
            if created:
                created_notes += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово! Добавлено групп: {created_groups}, стикеров: {created_notes}."
            )
        )
