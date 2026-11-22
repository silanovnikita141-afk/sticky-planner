"""ASGI-конфигурация для проекта sticky_planner."""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sticky_planner.settings")

application = get_asgi_application()
