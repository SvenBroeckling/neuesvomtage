from django.apps import AppConfig


class BaseConfig(AppConfig):
    default_auto_field = "django.db.models.AutoField"
    name = "base"

    def ready(self):
        from base import page_cache

        page_cache.connect_signals(self.get_models())
