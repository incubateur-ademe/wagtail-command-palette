from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models
from modelsearch import index


class BlockEntry(index.Indexed, models.Model):
    """
    One StreamField block of one object, as a row modelsearch can index.

    modelsearch indexes a StreamField as a single text per object, so a match
    cannot be traced back to a block. One indexed row per block can.
    """

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.CharField(max_length=255)
    content_object = GenericForeignKey("content_type", "object_id")
    block_id = models.CharField(max_length=255)
    text = models.TextField()

    search_fields = [
        index.SearchField("text"),
        index.AutocompleteField("text"),
    ]

    class Meta:
        indexes = [models.Index(fields=["content_type", "object_id"])]

    def __str__(self):
        return self.block_id
