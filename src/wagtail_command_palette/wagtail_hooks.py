from django.template.loader import render_to_string
from django.templatetags.static import static
from django.urls import include, path
from django.utils.html import format_html
from wagtail import hooks
from wagtail.admin.userbar import BaseItem

from wagtail_command_palette import views


@hooks.register("register_admin_urls")
def register_admin_urls():
    urls = [
        path("", views.results, name="results"),
        path("frame/", views.frame, name="frame"),
        path("block/<int:pk>/", views.BlockPreview.as_view(), name="block_preview"),
        path("image/<int:pk>/", views.image_preview, name="image_preview"),
        path("document/<int:pk>/", views.document_preview, name="document_preview"),
    ]
    return [path("command-palette/", include((urls, "wagtail_command_palette")))]


@hooks.register("insert_global_admin_css")
def global_admin_css():
    return format_html(
        '<link rel="stylesheet" href="{}">',
        static("wagtail_command_palette/palette.css"),
    )


@hooks.register("insert_global_admin_js")
def global_admin_js():
    return render_to_string("wagtail_command_palette/palette.html")


class PaletteUserbarItem(BaseItem):
    template_name = "wagtail_command_palette/userbar_item.html"


@hooks.register("construct_wagtail_userbar")
def add_userbar_item(request, items, page):
    items.append(PaletteUserbarItem())
