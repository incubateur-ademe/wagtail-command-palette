# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.1] - 2026-12-07

### Changed

- Faster block previews and block results: finding a block no longer extracts the
  text of every block of the page.
- Fewer queries per search: each category stops at its five results, and a page whose
  blocks match several times is loaded once.
- Saving an object only rewrites the index entries of the blocks that changed, instead
  of all of them.
- `update_block_index` loads the latest revision of each object in the same query.

## [0.2.0] - 2026-12-04

### Added

- Preview of images, and of the documents the browser can display (PDF by default).
- A "Search the admin" entry in the Wagtail userbar of the site, and Cmd+K / Ctrl+K on
  the site: the palette opens over the page.

### Changed

- The palette is now Wagtail's own dialog, and its results are fetched by Wagtail's
  `w-swap` controller: less JavaScript and CSS of its own, and the look of the admin.
- Previews sandbox themselves with a `Content-Security-Policy` header, instead of the
  `sandbox` attribute of the frame.

### Removed

- `BlockEntry.field_name` and `BlockEntry.block_type`, which nothing read. Run `migrate`.

## [0.1.0] - 2026-12-04

### Added

- A command palette for the Wagtail admin, opened with Cmd+K or Ctrl+K.
- Search of pages, images, documents and every other model indexed with
  django-modelsearch, grouped by model and limited to what the user may edit.
- Search of StreamField blocks, nested ones included, with a preview of the block
  and a link that opens the editor on it.
- "Go to": the admin menu items, submenus included.
- "Search in": a link to each search registered in the admin.
- `update_block_index` management command, to index the blocks that already exist.
- French translations.

<!-- TEMPLATE - keep below to copy for new releases -->
<!--


## [x.y.z] - YYYY-MM-DD

### Added

- ...

### Changed

- ...

### Removed

- ...

-->
