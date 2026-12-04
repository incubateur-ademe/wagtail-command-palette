from django.http import Http404
from django.shortcuts import get_object_or_404, render
from django.utils.functional import cached_property
from wagtail.admin.admin_url_finder import AdminURLFinder
from wagtail.admin.views.generic.preview import StreamFieldBlockPreview

from wagtail_command_palette.blocks import find_block, latest
from wagtail_command_palette.models import BlockEntry
from wagtail_command_palette.search import search


def results(request):
    query = request.GET.get("q", "").strip()
    return render(
        request,
        "wagtail_command_palette/results.html",
        {"query": query, "categories": search(request, query)},
    )


class BlockPreview(StreamFieldBlockPreview):
    """Wagtail's block preview, with the content of an indexed block."""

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
