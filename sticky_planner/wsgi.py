"""WSGI-конфигурация для проекта sticky_planner."""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sticky_planner.settings")

application = get_wsgi_application()
