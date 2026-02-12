"""App configuration for the queue app"""
from django.apps import AppConfig


class QueueAppConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "queue_app"
    verbose_name = "Queue Management"

    def ready(self):
        import queue_app.signals  # noqa: F401
