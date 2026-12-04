from django.db import models
from modelsearch import index
from wagtail import blocks
from wagtail.admin.panels import FieldPanel
from wagtail.fields import StreamField
from wagtail.images.blocks import ImageBlock
from wagtail.models import Page
from wagtail.snippets.models import register_snippet


class SectionBlock(blocks.StructBlock):
    title = blocks.CharBlock()
    content = blocks.StreamBlock(
        [("paragraph", blocks.RichTextBlock()), ("quote", blocks.BlockQuoteBlock())]
    )

    class Meta:
        icon = "placeholder"


class ArticlePage(Page):
    body = StreamField(
        [
            ("heading", blocks.CharBlock(icon="title")),
            ("paragraph", blocks.RichTextBlock()),
            ("section", SectionBlock()),
            ("image", ImageBlock()),
        ],
        blank=True,
    )

    content_panels = [*Page.content_panels, FieldPanel("body")]


@register_snippet
class Advert(index.Indexed, models.Model):
    text = models.CharField(max_length=255)
    body = StreamField([("quote", blocks.BlockQuoteBlock())], blank=True)

    search_fields = [index.SearchField("text"), index.AutocompleteField("text")]

    def __str__(self):
        return self.text
