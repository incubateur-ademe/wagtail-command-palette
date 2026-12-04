"""Extract the blocks of StreamFields and keep their BlockEntry rows in sync."""

from collections.abc import Mapping
from functools import cache

from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.utils.html import strip_tags
from wagtail.blocks import StreamBlock, StructBlock
from wagtail.fields import StreamField
from wagtail.models import Revision

from wagtail_command_palette.models import BlockEntry


@cache
def stream_fields(model):
    return [f for f in model._meta.get_fields() if isinstance(f, StreamField)]


def _own_text(block, value, found):
    """
    Return the searchable texts of `value` that no nested stream block owns,
    appending every stream block met on the way to `found` as (child, texts).

    A section holding a nested stream is then found by its own title, and its
    children by their own content, instead of the section matching for all.
    """
    if value is None:
        return []
    if isinstance(block, StreamBlock):
        for child in value:
            found.append((child, _own_text(child.block, child.value, found)))
        return []
    # Not every StructBlock holds a dict: the value of ImageBlock is an image.
    if isinstance(block, StructBlock) and isinstance(value, Mapping):
        return [
            text
            for name, sub_block in block.child_blocks.items()
            for text in _own_text(sub_block, value.get(name), found)
        ]
    return block.get_searchable_content(value)


def get_blocks(obj):
    """Return (field name, stream child, text) for every stream block of `obj`."""
    blocks = []
    for field in stream_fields(type(obj)):
        found = []
        _own_text(field.stream_block, getattr(obj, field.name), found)
        blocks += [
            # Rich text is indexed as HTML source: keep the words only.
            (field.name, child, strip_tags(" ".join(texts)).strip())
            for child, texts in found
        ]
    return blocks


def find_block(obj, block_id):
    """Return the stream child of `obj` with this id, or None."""
    for _, child, _ in get_blocks(obj):
        if child.id == block_id:
            return child


def latest(obj):
    """Return `obj` as the editor shows it: its latest revision when it has one."""
    revision = getattr(obj, "latest_revision", None)
    return revision.as_object() if revision else obj


def index_object(obj):
    """Rewrite the BlockEntry rows of `obj` from its current StreamField values."""
    content_type = ContentType.objects.get_for_model(obj)
    entries = BlockEntry.objects.filter(content_type=content_type, object_id=obj.pk)
    rows = {
        child.id: (field_name, child.block_type, text)
        for field_name, child, text in get_blocks(obj)
        if child.id and text
    }
    current = {e.block_id: (e.field_name, e.block_type, e.text) for e in entries}
    if rows == current:
        return
    with transaction.atomic():
        # One by one, not in bulk: modelsearch indexes on post_save/post_delete.
        for entry in entries:
            entry.delete()
        for block_id, (field_name, block_type, text) in rows.items():
            BlockEntry.objects.create(
                content_type=content_type,
                object_id=obj.pk,
                field_name=field_name,
                block_id=block_id,
                block_type=block_type,
                text=text,
            )


def _on_save(sender, instance, raw=False, **kwargs):
    if raw:
        return
    if sender is Revision:
        model = instance.content_type.model_class()
        if model and stream_fields(model):
            index_object(instance.as_object())
    # With revisions, the latest one is indexed, not the live fields.
    elif stream_fields(sender) and not getattr(instance, "latest_revision_id", None):
        index_object(instance)


def _on_delete(sender, instance, **kwargs):
    if sender is not BlockEntry and stream_fields(sender):
        for entry in BlockEntry.objects.filter(
            content_type=ContentType.objects.get_for_model(sender),
            object_id=instance.pk,
        ):
            entry.delete()


def connect_signals():
    post_save.connect(_on_save, dispatch_uid="wagtail_command_palette_save")
    post_delete.connect(_on_delete, dispatch_uid="wagtail_command_palette_delete")
