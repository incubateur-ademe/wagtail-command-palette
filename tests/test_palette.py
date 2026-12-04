import json

import pytest

from django.contrib.auth.models import Permission, User
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.urls import reverse
from wagtail.documents import get_document_model
from wagtail.images import get_image_model
from wagtail.images.tests.utils import get_test_image_file
from wagtail.models import Page, Site

from wagtail_command_palette.models import BlockEntry
from wagtail_command_palette.test.models import Advert, ArticlePage


pytestmark = pytest.mark.django_db

RESULTS_URL = reverse("wagtail_command_palette:results")

BODY = [
    {"type": "heading", "id": "h1", "value": "Budget forecast"},
    {
        "type": "section",
        "id": "s1",
        "value": {
            "title": "Outer section",
            "content": [
                {"type": "paragraph", "id": "p1", "value": "<p>Inner <b>words</b></p>"}
            ],
        },
    },
]


@pytest.fixture
def page():
    root = Page.objects.get(depth=1)
    return root.add_child(
        instance=ArticlePage(
            title="Budget report", slug="report", body=json.dumps(BODY)
        )
    )


def texts():
    return dict(BlockEntry.objects.values_list("block_id", "text"))


def test_each_block_owns_its_text_and_not_the_text_of_nested_blocks(page):
    assert texts() == {
        "h1": "Budget forecast",
        "s1": "Outer section",
        "p1": "Inner words",
    }


def test_latest_revision_is_indexed_rather_than_live_content(page):
    page.body = json.dumps([{"type": "heading", "id": "h1", "value": "Draft title"}])
    page.save_revision()

    assert texts() == {"h1": "Draft title"}


def test_deleting_the_owner_removes_its_blocks(page):
    page.delete()

    assert not BlockEntry.objects.exists()


def test_update_block_index_rebuilds_missing_entries(page):
    BlockEntry.objects.all().delete()

    call_command("update_block_index")

    assert set(texts()) == {"h1", "s1", "p1"}


def test_block_result_links_to_the_block_in_the_editor_and_previews_it(
    admin_client, page
):
    entry = BlockEntry.objects.get(block_id="p1")
    preview_url = reverse("wagtail_command_palette:block_preview", args=[entry.pk])

    html = admin_client.get(RESULTS_URL, {"q": "inner"}).content.decode()
    preview = admin_client.get(preview_url)

    assert f'href="/admin/pages/{page.pk}/edit/#block-p1-section"' in html
    assert f'data-preview="{preview_url}"' in html
    assert "Paragraph · Budget report" in html
    assert "Inner <b>words</b>" in preview.content.decode()
    assert preview["X-Frame-Options"] == "SAMEORIGIN"
    assert preview["Content-Security-Policy"] == "sandbox allow-same-origin"


def test_partial_words_match(admin_client, page):
    html = admin_client.get(RESULTS_URL, {"q": "forec"}).content.decode()

    assert "#block-h1-section" in html


def test_results_are_grouped_by_category(admin_client, page):
    Advert.objects.create(text="Budget sale")

    response = admin_client.get(RESULTS_URL, {"q": "budget"})

    labels = [category["label"] for category in response.context["categories"]]
    assert labels == ["Pages", "Blocks", "Adverts", "Search in"]
    html = response.content.decode()
    assert f'href="/admin/pages/{page.pk}/edit/"' in html
    assert "Budget sale" in html
    assert 'href="/admin/pages/search/?q=budget"' in html
    assert "{#" not in html  # a template comment over two lines shows as text


def test_admin_menu_items_are_found(admin_client):
    response = admin_client.get(RESULTS_URL, {"q": "snip"})

    (category,) = response.context["categories"][:1]
    assert category["label"] == "Go to"
    assert [r["title"] for r in category["results"]] == ["Snippets"]


def test_empty_query_lists_the_admin_menu(admin_client):
    response = admin_client.get(RESULTS_URL)

    assert [c["label"] for c in response.context["categories"]] == ["Go to"]


def test_user_who_cannot_edit_the_owner_gets_neither_result_nor_preview(client, page):
    user = User.objects.create_user("reader", password="x")  # noqa: S106
    user.user_permissions.add(Permission.objects.get(codename="access_admin"))
    client.force_login(user)
    entry = BlockEntry.objects.get(block_id="h1")

    response = client.get(RESULTS_URL, {"q": "budget"})
    preview = client.get(
        reverse("wagtail_command_palette:block_preview", args=[entry.pk])
    )

    assert "#block-h1-section" not in response.content.decode()
    assert preview.status_code == 404


def test_anonymous_user_is_sent_to_login(client):
    assert client.get(RESULTS_URL, {"q": "budget"}).status_code == 302


def test_image_block_is_indexed_by_its_alt_text(page):
    image = get_image_model().objects.create(
        title="Chart", file=get_test_image_file(), width=1, height=1
    )
    page.body = json.dumps(
        [
            {
                "type": "image",
                "id": "i1",
                "value": {"image": image.pk, "alt_text": "Spending chart"},
            }
        ]
    )
    page.save_revision()

    assert texts() == {"i1": "Spending chart"}


def test_image_result_previews_the_image_in_a_sandboxed_frame(admin_client):
    image = get_image_model().objects.create(
        title="Budget chart", file=get_test_image_file(), width=640, height=480
    )
    preview_url = reverse("wagtail_command_palette:image_preview", args=[image.pk])

    html = admin_client.get(RESULTS_URL, {"q": "chart"}).content.decode()
    preview = admin_client.get(preview_url)

    assert f'data-preview="{preview_url}"' in html
    assert preview["Content-Type"].startswith("image/")
    assert preview["X-Frame-Options"] == "SAMEORIGIN"
    assert preview["Content-Security-Policy"] == "sandbox allow-same-origin"


def test_only_a_document_shown_inline_has_a_preview(admin_client):
    Document = get_document_model()
    pdf = Document.objects.create(
        title="Budget pdf", file=ContentFile(b"%PDF-1.4", name="budget.pdf")
    )
    sheet = Document.objects.create(
        title="Budget sheet", file=ContentFile(b"a,b", name="budget.csv")
    )
    pdf_url = reverse("wagtail_command_palette:document_preview", args=[pdf.pk])
    sheet_url = reverse("wagtail_command_palette:document_preview", args=[sheet.pk])

    html = admin_client.get(RESULTS_URL, {"q": "budget"}).content.decode()
    preview = admin_client.get(pdf_url)

    assert f'data-preview="{pdf_url}"' in html
    assert sheet_url not in html
    assert preview["Content-Type"] == "application/pdf"
    assert preview["Content-Disposition"].startswith("inline")
    assert preview["X-Frame-Options"] == "SAMEORIGIN"


def test_previews_need_the_permission_to_edit(client):
    image = get_image_model().objects.create(
        title="Chart", file=get_test_image_file(), width=640, height=480
    )
    document = get_document_model().objects.create(
        title="Pdf", file=ContentFile(b"%PDF-1.4", name="a.pdf")
    )
    user = User.objects.create_user("reader", password="x")  # noqa: S106
    user.user_permissions.add(Permission.objects.get(codename="access_admin"))
    client.force_login(user)

    image_preview = client.get(
        reverse("wagtail_command_palette:image_preview", args=[image.pk])
    )
    document_preview = client.get(
        reverse("wagtail_command_palette:document_preview", args=[document.pk])
    )

    assert image_preview.status_code in (302, 403)
    assert document_preview.status_code == 404


def test_userbar_of_the_site_opens_the_palette_in_a_frame(admin_client, page):
    page.save_revision().publish()
    site = Site.objects.get(is_default_site=True)
    site.root_page = page
    site.save()

    html = admin_client.get("/").content.decode()
    frame = admin_client.get(reverse("wagtail_command_palette:frame"))

    assert 'href="//testserver/admin/#command-palette"' in html
    assert (
        'data-wcp-frame="//testserver/admin/command-palette/frame/#command-palette"'
        in html
    )
    assert "wagtail_command_palette/userbar.js" in html
    assert frame["X-Frame-Options"] == "SAMEORIGIN"
    assert 'id="wcp"' in frame.content.decode()
