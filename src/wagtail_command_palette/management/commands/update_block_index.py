from django.apps import apps
from django.core.management.base import BaseCommand

from wagtail_command_palette.blocks import index_object, latest, stream_fields


class Command(BaseCommand):
    help = "Index the StreamField blocks of every object for the command palette."

    def handle(self, **options):
        for model in apps.get_models():
            if not stream_fields(model):
                continue
            count = 0
            objects = model._default_manager.all()
            if hasattr(model, "latest_revision"):
                objects = objects.select_related("latest_revision")
            for obj in objects.iterator(chunk_size=500):
                # A page of a subclass is indexed with its own model, not here.
                if getattr(obj, "specific_class", model) is not model:
                    continue
                index_object(latest(obj))
                count += 1
            self.stdout.write(f"{model._meta.label}: {count}")
