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
    """Return (stream child, text) for every stream block of `obj`."""
    found = []
    for field in stream_fields(type(obj)):
        _own_text(field.stream_block, getattr(obj, field.name), found)
    # Rich text is indexed as HTML source: keep the words only.
    return [(child, strip_tags(" ".join(texts)).strip()) for child, texts in found]


def _children(block, value):
    """Yield the stream children in `value`, nested ones included."""
    if value is None:
        return
    if isinstance(block, StreamBlock):
        for child in value:
            yield child
            yield from _children(child.block, child.value)
    elif isinstance(block, StructBlock) and isinstance(value, Mapping):
        for name, sub_block in block.child_blocks.items():
            yield from _children(sub_block, value.get(name))


def stream_children(obj):
    """Yield every stream block of `obj`, without extracting its text as get_blocks does."""
    for field in stream_fields(type(obj)):
        yield from _children(field.stream_block, getattr(obj, field.name))


def find_block(obj, block_id):
    """Return the stream child of `obj` with this id, or None."""
    return next((child for child in stream_children(obj) if child.id == block_id), None)


def latest(obj):
    """Return `obj` as the editor shows it: its latest revision when it has one."""
    revision = getattr(obj, "latest_revision", None)
    return revision.as_object() if revision else obj


def index_object(obj):
    """Rewrite the BlockEntry rows of `obj` from its current StreamField values."""
    content_type = ContentType.objects.get_for_model(obj)
    entries = {
        entry.block_id: entry
        for entry in BlockEntry.objects.filter(
            content_type=content_type, object_id=obj.pk
        )
    }
    rows = {child.id: text for child, text in get_blocks(obj) if child.id and text}
    # Only the blocks that changed: each write also updates the search index.
    with transaction.atomic():
        # One by one, not in bulk: modelsearch indexes on post_save/post_delete.
        for block_id, entry in entries.items():
            if block_id not in rows:
                entry.delete()
            elif entry.text != rows[block_id]:
                entry.text = rows[block_id]
                entry.save(update_fields=["text"])
        for block_id, text in rows.items():
            if block_id in entries:
                continue
            BlockEntry.objects.create(
                content_type=content_type,
                object_id=obj.pk,
                block_id=block_id,
                text=text,
            )


def _on_save(sender, instance, raw=False, **kwargs):
    if raw:
        return
    if sender is Revision:
        # From the ContentType cache: every revision of any model comes here.
        model = ContentType.objects.get_for_id(instance.content_type_id).model_class()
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
