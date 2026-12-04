# wagtail-command-palette

A <kbd>Cmd</kbd>+<kbd>K</kbd> command palette for the Wagtail admin. One search box finds:

| Category | What it holds | How it is searched |
| --- | --- | --- |
| **Go to** | Every admin menu item the user can see, submenus included | Label contains the words typed |
| **Pages** | All page types | [django-modelsearch](https://github.com/wagtail/django-modelsearch) |
| **Blocks** | Every StreamField block, nested ones too, of pages and of any other model | django-modelsearch |
| One per indexed model | Images, documents, snippets with `search_fields`… | django-modelsearch |
| **Search in** | Every search the admin registers (`register_admin_search_area`), with the query filled in | A link to that search |

A block result shows the rendered block beside the list and opens the editor scrolled to that block. Images are previewed the same way, and so are the documents the browser can display (PDF by default, see `WAGTAILDOCS_INLINE_CONTENT_TYPES`).

The palette is built from the admin's own parts: Wagtail's dialog, its `w-swap` controller to fetch results as you type, its icons and type styles. The package adds about 55 lines of JavaScript (the shortcut and the arrow keys) and 80 of CSS.

Results follow permissions: an object the user may not edit is left out, and so are its blocks.

## Install

```sh
uv add wagtail-command-palette
```

```python
INSTALLED_APPS = [
    "wagtail_command_palette",
    # …
    "wagtail.search",
]
```

```sh
./manage.py migrate
./manage.py update_block_index  # once, to index the blocks that already exist
```

Blocks are then kept in sync when an object or one of its revisions is saved.

Requires Wagtail 7.4 or later. Works with any modelsearch backend (database, Elasticsearch, OpenSearch).

On the site itself, the Wagtail userbar gets a "Search the admin" entry, and Cmd+K / Ctrl+K works too. The palette opens over the page, in a frame on the admin, and a result opens in the whole window. This needs the admin on the same origin as the site, and a site Content-Security-Policy that lets the site frame itself (`frame-src 'self'`). Elsewhere, or without JavaScript, the entry leads to the admin with the palette open.

## Keyboard

| Key | Action |
| --- | --- |
| <kbd>Cmd</kbd>+<kbd>K</kbd> / <kbd>Ctrl</kbd>+<kbd>K</kbd> | Open or close the palette |
| <kbd>↑</kbd> <kbd>↓</kbd> | Move through the results |
| <kbd>Enter</kbd> | Open the selected result |
| <kbd>Esc</kbd> | Close |

In a rich text field the shortcut stays Draftail's "add a link": click outside the field first.

## How blocks are searched

modelsearch indexes a StreamField as one text per object, so it can tell which page matched but not which block. This package stores one `BlockEntry` row per block, itself indexed with modelsearch, so blocks are ranked, filtered and linked one by one.

- **Nested blocks**: a block inside a nested `StreamBlock` gets its own entry, and its text is taken out of its parent's. A section is found by its title, its paragraphs by their words.
- **Drafts**: for models with revisions (pages included), the latest revision is indexed, since that is what the editor opens.
- **Preview**: the block is rendered with [Wagtail's block preview template](https://docs.wagtail.org/en/stable/advanced_topics/streamfield_block_previews.html). Override `wagtailcore/shared/block_preview.html` to load your site's CSS, as for the block picker. The preview is sent with a `Content-Security-Policy: sandbox` header, so no script runs in it.
- **Images and documents** are previewed by Wagtail's own views (the image preview of the URL generator, the document view), which this package only allows in a frame. Previewing a document counts as serving it: the `document_served` signal is sent.
- Only blocks with searchable text are indexed: an image block without a caption is not found.

## Limits

- Models that are not indexed with modelsearch (users, snippets without `search_fields`) are reached through their **Search in** link, not listed directly.
- Each category shows 5 results.
- The excerpt of a block is centred on the words as typed. A match found by stemming shows the start of the block instead.

## Development

```sh
just install
just test
just demo  # http://localhost:8000/admin/, admin / admin
```
