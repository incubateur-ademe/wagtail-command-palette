from django.apps import AppConfig


class WagtailCommandPaletteAppConfig(AppConfig):
    label = "wagtail_command_palette"
    name = "wagtail_command_palette"
    verbose_name = "Wagtail command palette"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self):
        from wagtail_command_palette import blocks

        blocks.connect_signals()
