from django.apps import AppConfig


class TestAppConfig(AppConfig):
    label = "palette_test"
    name = "wagtail_command_palette.test"
    default_auto_field = "django.db.models.BigAutoField"
