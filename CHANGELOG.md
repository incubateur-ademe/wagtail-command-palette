# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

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
