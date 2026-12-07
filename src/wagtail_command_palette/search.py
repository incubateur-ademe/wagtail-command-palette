"""What the palette finds for a query, by category."""

from itertools import islice

from django.urls import reverse
from django.utils.http import urlencode
from django.utils.text import capfirst
from django.utils.translation import gettext as _
from modelsearch.backends import get_search_backend
from modelsearch.index import get_indexed_models
from wagtail.admin.admin_url_finder import AdminURLFinder
from wagtail.admin.menu import admin_menu
from wagtail.admin.search import admin_search_areas
from wagtail.documents.models import AbstractDocument
from wagtail.images.models import AbstractImage
from wagtail.models import Page

from wagtail_command_palette.blocks import latest, stream_children
from wagtail_command_palette.models import BlockEntry


LIMIT = 5

ICONS = {
    Page: "doc-empty-inverse",
    AbstractImage: "image",
    AbstractDocument: "doc-full",
}


def _hits(query, model):
    """
    Partial-word matches on autocomplete fields, then whole-word matches anywhere.

    A generator, and the searches are lazy: the second one only runs when the
    first has not filled the category.
    """
    backend = get_search_backend()
    # ponytail: fetches twice the limit to make up for results the user may not
    # edit; filter on permissions in the query if whole categories come up short.
    fetch = LIMIT * 2
    searches = [backend.search(query, model, operator="and")]
    if model.get_autocomplete_search_fields():
        searches.insert(0, backend.autocomplete(query, model, operator="and"))
    seen = set()
    for results in searches:
        for hit in results[:fetch]:
            if hit.pk not in seen:
                seen.add(hit.pk)
                yield hit


def _title(obj):
    return getattr(obj, "get_admin_display_title", obj.__str__)()


def _icon(model):
    viewset = getattr(model, "snippet_viewset", None)
    if viewset:
        return viewset.icon
    return next((i for base, i in ICONS.items() if issubclass(model, base)), "snippet")


def _preview_url(obj):
    if isinstance(obj, AbstractImage):
        return reverse("wagtail_command_palette:image_preview", args=[obj.pk])
    # A document the browser would download cannot be shown.
    if isinstance(obj, AbstractDocument) and obj.content_disposition == "inline":
        return reverse("wagtail_command_palette:document_preview", args=[obj.pk])


def _excerpt(text, query, width=100):
    # ponytail: modelsearch returns no highlights, so this looks for the query
    # words as typed; a stemmed match falls back to the start of the text.
    lower = text.lower()
    found = [p for word in query.lower().split() if (p := lower.find(word)) >= 0]
    start = max(min(found, default=0) - 30, 0)
    end = start + width
    return ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")


def _menu_items(menu, request, prefix=""):
    for item in menu.menu_items_for_request(request):
        label = f"{prefix}{item.label}"
        if hasattr(item, "menu"):
            yield from _menu_items(item.menu, request, f"{label} › ")
        else:
            yield {"title": label, "url": item.url, "icon": item.icon_name}


def _models(request, query, finder):
    models = [m for m in get_indexed_models() if m is not BlockEntry]
    # A model indexed under a parent (every page type) is found through it.
    roots = [
        m for m in models if not any(m is not o and issubclass(m, o) for o in models)
    ]
    for model in sorted(roots, key=lambda m: m is not Page):
        editable = (
            (obj, url)
            for obj in _hits(query, model)
            if (url := finder.get_edit_url(obj))
        )
        yield {
            "label": capfirst(model._meta.verbose_name_plural),
            "results": [
                {
                    "title": _title(obj),
                    "url": url,
                    "icon": _icon(model),
                    "meta": getattr(obj, "page_type_display_name", ""),
                    "preview_url": _preview_url(obj),
                }
                for obj, url in islice(editable, LIMIT)
            ],
        }


def _blocks(request, query, finder):
    # Several blocks of one owner often match: load it, check it and walk its
    # latest revision once.
    owners = {}

    def owner_of(entry):
        key = (entry.content_type_id, entry.object_id)
        if key not in owners:
            owner = entry.content_object
            url = owner and finder.get_edit_url(owner)
            children = {c.id: c for c in stream_children(latest(owner))} if url else {}
            owners[key] = owner, url, children
        return owners[key]

    results = []
    for entry in _hits(query, BlockEntry):
        if len(results) == LIMIT:
            break
        owner, url, children = owner_of(entry)
        child = children.get(entry.block_id)
        if not child:
            continue
        results.append(
            {
                "title": _excerpt(entry.text, query),
                "url": f"{url}#block-{entry.block_id}-section",
                "icon": child.block.meta.icon,
                "meta": f"{child.block.label} · {_title(owner)}",
                "preview_url": reverse(
                    "wagtail_command_palette:block_preview", args=[entry.pk]
                ),
            }
        )
    return {"label": _("Blocks"), "results": results}


def search(request, query):
    """Return the non-empty categories of results as dicts of label and results."""
    words = query.lower().split()
    categories = [
        {
            "label": _("Go to"),
            "results": [
                item
                for item in _menu_items(admin_menu, request)
                if all(word in item["title"].lower() for word in words)
            ],
        }
    ]
    if query:
        finder = AdminURLFinder(request.user)
        models = list(_models(request, query, finder))
        categories += [*models[:1], _blocks(request, query, finder), *models[1:]]
        # Every search the admin offers, including the ones of models that are
        # not indexed with modelsearch (users, for one).
        categories.append(
            {
                "label": _("Search in"),
                "results": [
                    {
                        "title": area.label,
                        "url": f"{area.url}?{urlencode({'q': query})}",
                        "icon": area.icon_name or "search",
                    }
                    for area in admin_search_areas.search_items_for_request(request)
                ],
            }
        )
    return [category for category in categories if category["results"]]
