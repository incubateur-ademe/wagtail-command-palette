from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.functional import cached_property
from wagtail.admin.admin_url_finder import AdminURLFinder
from wagtail.admin.views.generic.preview import StreamFieldBlockPreview
from wagtail.documents import get_document_model
from wagtail.documents.views.serve import serve
from wagtail.images import get_image_model
from wagtail.images.views.images import preview
from wagtail.utils.decorators import xframe_options_sameorigin_override

from wagtail_command_palette.blocks import find_block, latest
from wagtail_command_palette.models import BlockEntry
from wagtail_command_palette.search import search


@xframe_options_sameorigin_override
def frame(request):
    """The palette alone, for the frame the userbar opens over the site."""
    return render(request, "wagtail_command_palette/frame.html")


def results(request):
    query = request.GET.get("q", "").strip()
    return render(
        request,
        "wagtail_command_palette/results.html",
        {"query": query, "categories": search(request, query)},
    )


# What a preview may do in the palette's iframe: nothing. A block may hold raw
# HTML, and an SVG image scripts, written by another editor.
SANDBOX = "sandbox allow-same-origin"


@xframe_options_sameorigin_override
def image_preview(request, pk):
    """Wagtail's image preview, allowed in a frame."""
    # Wagtail checks the permission in its view only from 7.4.x on.
    image = get_object_or_404(get_image_model(), pk=pk)
    if not AdminURLFinder(request.user).get_edit_url(image):
        raise Http404
    response = preview(request, pk, "max-1000x1000")
    response["Content-Security-Policy"] = SANDBOX
    return response


@xframe_options_sameorigin_override
def document_preview(request, pk):
    """Wagtail's document view, allowed in a frame."""
    document = get_object_or_404(get_document_model(), pk=pk)
    if not AdminURLFinder(request.user).get_edit_url(document):
        raise Http404
    return serve(request, document.pk, document.filename)


class BlockPreview(StreamFieldBlockPreview):
    """Wagtail's block preview, with the content of an indexed block."""

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        response["Content-Security-Policy"] = SANDBOX
        return response

    @cached_property
    def child(self):
        entry = get_object_or_404(BlockEntry, pk=self.kwargs["pk"])
        owner = entry.content_object
        if not owner or not AdminURLFinder(self.request.user).get_edit_url(owner):
            raise Http404
        child = find_block(latest(owner), entry.block_id)
        if not child:
            raise Http404
        return child

    @cached_property
    def block_def(self):
        return self.child.block

    @cached_property
    def block_value(self):
        return self.child.value
