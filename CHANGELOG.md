# Changelog

All notable changes to this project are documented in this file, and this project adheres to [Semantic Versioning](https://semver.org/).
Entries are generated from commit messages ([Conventional Commits](https://www.conventionalcommits.org/)) by [release-please](https://github.com/googleapis/release-please), in release pull requests where they can be edited; earlier entries follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [7.1.0](https://github.com/adrienbrignon/mkdocs-exporter/compare/v7.0.0...v7.1.0) (2026-12-05)


### Added

* built-in buttons to download or view documents and books (`preset`) ([9dfeebc](https://github.com/adrienbrignon/mkdocs-exporter/commit/9dfeebca6e4e0dd9c4e5eef2d3c18ad7de82404b))
* buttons on the pages of websites built by Zensical ([24aa60a](https://github.com/adrienbrignon/mkdocs-exporter/commit/24aa60afb138e84e3630a8ba3f7e54e102d6c798))


### Fixed

* **books:** no blank page after the front covers of books when pages start with inline content ([6832522](https://github.com/adrienbrignon/mkdocs-exporter/commit/68325220c56cd9ccac6d49d3c20525794e7589c9))
* export pages of Zensical websites excluded from search, or with search disabled ([6e43c88](https://github.com/adrienbrignon/mkdocs-exporter/commit/6e43c882c749b9450f53418dc1a9da83c5ab0fed))
* follow the navigation of minified Zensical websites ([4189a80](https://github.com/adrienbrignon/mkdocs-exporter/commit/4189a801c8206e5421d0c96282f32ccde1e208b9)), closes [#95](https://github.com/adrienbrignon/mkdocs-exporter/issues/95)
* stop adding blank pages after covers in books of Zensical websites ([ee2cdad](https://github.com/adrienbrignon/mkdocs-exporter/commit/ee2cdadcd8366480a7f5bacf728098a13dfa73ec)), closes [#95](https://github.com/adrienbrignon/mkdocs-exporter/issues/95)
* title the pages of Zensical websites like their navigation ([ea11e0c](https://github.com/adrienbrignon/mkdocs-exporter/commit/ea11e0c56596087d3f563e34cedd746a50395d84)), closes [#95](https://github.com/adrienbrignon/mkdocs-exporter/issues/95)

## [7.0.0](https://github.com/adrienbrignon/mkdocs-exporter/compare/v6.2.0...v7.0.0) (2026-11-17)

Read the [migration guide](https://adrienbrignon.github.io/mkdocs-exporter/how-to/migrating-to-v7/) when upgrading from v6.

### Added

- Books (`formats.pdf.books`): pages combined into single documents, with bookmarks following the navigation and the pages' headings (`outline`), links between pages pointing within the book (#52), and a table of contents with page numbers (`toc`) (#46).
- Several books, selecting pages with patterns (`include`, `exclude`) (#31), whose pages can start on right-hand pages (`start: odd`) (#67).
- Documents of pages can start with a table of contents of their headings (`formats.pdf.toc`) (#24).
- Headers and footers with placeholders (`header`, `footer`: `{page}`, `{pages}`, `{page_title}`, `{section}`...) (#84).
- Cover pages are Jinja templates, with or without the macros plugin (#50).
- Documents and books are tagged for screen readers, with bookmarks and their language (`tagged` disables it for a book).
- Per-page options under the `exporter` key of the front matter (`exporter.pdf.enabled`, `exporter.pdf.covers`, `exporter.pdf.toc.enabled`, `exporter.buttons`), validated, with defaults for a directory in `.meta.yml` files (Material's `meta` plugin).
- `mkdocs-exporter build` exports websites built by Zensical, once they are built (experimental).
- A ready-made button downloading the book a page is part of (`mkdocs_exporter.formats.pdf.buttons.book`).
- Unchanged documents are reused from a cache (`formats.pdf.cache`).
- `formats.pdf.serve` to generate documents while serving (the browser is kept open between rebuilds).
- `formats.pdf.browser.channel` and `formats.pdf.browser.delay` options (#81).
- `mkdocs-exporter-ignore` and `mkdocs-exporter-only` classes, for content of the website or of documents only (#33).
- `page-break`, `page-break-before` and `avoid-page-break` classes (#63).
- `MkDocsExporter.before` and `MkDocsExporter.after` hooks.
- Support for ProperDocs, for Python 3.15, and for themes without dedicated support (#68).
- Distributions are published with their build provenance (PEP 740 attestations on PyPI).

### Changed

- Documents are printed by Chromium itself instead of the Paged.js polyfill: about 2.4 times faster, with better CSS support (nesting, `@page` rules in media queries, different page sizes). Paged.js can still be loaded with `formats.pdf.scripts`.
- Requires Python 3.11.5+, MkDocs 1.6+ (#72) and Playwright 1.53+ (Chromium 138).
- Books are printed as a single document instead of rendering every page again and merging the documents: about 3 times faster on a 200-page website, with page counters continuous in custom stylesheets, identifiers of different pages kept apart (footnotes, tabs) and bookmarks pointing exactly at their headings.
- Documents are rendered twice as many at a time as there are CPUs, up to 8, by default (`formats.pdf.concurrency`, 4 before).
- Pages are served to the browser by a local HTTP server: absolute paths, `srcset`, CSS `url()` and fetches resolve like on the website (#58, #62, #65).
- Pagination failures are reported immediately with the JavaScript error instead of timing out (#59, #79), and a failing page no longer prevents the others from being rendered; a missing browser is reported with the command installing it.
- Documents are not generated by `mkdocs serve` by default (#78).
- Cover pages are no longer part of the website, nor processed as Markdown; the back cover comes after footnotes (#17).
- `formats.pdf.url` replaces the root of the website in links.
- The theme's scripts run in documents (e.g. Material's diagrams are rendered like on the website).
- The plugin no longer replaces the global asyncio event loop (#45, #47, #49).

### Fixed

- Download buttons link to the right document with `use_directory_urls: false` (#44, #60, #73).
- Page numbers of books account for the actual size of removed covers (#66).
- Backgrounds of pages set by `@page` rules (e.g. a full-bleed cover's) are no longer hidden by the website's background.
- Wide content and pages of different sizes no longer shrink every page of a document; content printed on pages of another size (e.g. landscape pages for wide tables) is laid out with their width.
- Pages listed twice in the navigation, or skipped by dirty rebuilds, no longer break books (#48, #51).
- Stylesheets excluded from the build are no longer rewritten (#85).
- `mailto:` and other non-HTTP links are preserved.
- The `metadata` of books is honored.
- Scripts are injected even when no stylesheet is configured.
- The back cover is no longer broken when a page doesn't end with a blank line (#82).

### Deprecated

- `formats.pdf.aggregator`, replaced by `formats.pdf.books` (a list of books).
- The top-level front matter keys `pdf`, `covers`, `hide: [covers]`, `toc`, `buttons` and `pdf-icon`, replaced by the `exporter` key (they still work, with a warning, which fails builds run with `--strict`).
- `data-teleport`, replaced by `data-mkdocs-exporter-teleport`, and `data-decompose="true"`, replaced by the `mkdocs-exporter-only` class.
- `mkdocs_exporter.formats.pdf.buttons.download.icon`, which read `pdf-icon`.

### Removed

- The bundled Paged.js (see the migration guide).
- Sass support: stylesheets must be plain CSS.
- The internal modules of v6 (see the migration guide).

## [7.0.0-rc.2](https://github.com/adrienbrignon/mkdocs-exporter/compare/v7.0.0-rc.1...v7.0.0-rc.2) (2026-11-16)

### Added

- Per-page options under the `exporter` key of the front matter (`exporter.pdf.enabled`, `exporter.pdf.covers`, `exporter.pdf.toc.enabled`, `exporter.buttons`), validated: a misspelled option or a value of the wrong type fails the build. Defaults for a directory can come from `.meta.yml` files (Material's `meta` plugin).
- `mkdocs-exporter build` exports websites built by Zensical, once they are built (experimental).
- `data-mkdocs-exporter-teleport` moves elements elsewhere in documents and pages (e.g. a cover's styles to the head).

### Changed

- Requires Python 3.11.5+.
- Documents and books no longer carry duplicates of shared objects (e.g. the color profile of images): this documentation's book is 5 % smaller.

### Fixed

- The "Object count … exceeds defined trailer size" message printed while finishing books with images.

### Deprecated

- The top-level front matter keys `pdf`, `covers`, `hide: [covers]`, `toc`, `buttons` and `pdf-icon`, replaced by the `exporter` key (they still work, with a warning, which fails builds run with `--strict`).
- The `data-teleport` attribute, replaced by `data-mkdocs-exporter-teleport` (still supported, with a warning).

## [7.0.0-rc.1](https://github.com/adrienbrignon/mkdocs-exporter/compare/v6.2.0...v7.0.0-rc.1) (2026-11-16)

Read the [migration guide](https://adrienbrignon.github.io/mkdocs-exporter/migration/v7/) when upgrading from v6.

### Added

- Combined documents have bookmarks following the navigation and the pages' headings (`outline`).
- Links between pages of combined documents point within the document (#52).
- Combined documents can have a table of contents with page numbers (`toc`) (#46).
- Documents of pages can start with a table of contents of their headings (`formats.pdf.toc`, or `toc` in a page's front matter) (#24).
- Several combined documents can be generated, selecting pages with patterns (`books`, `include`, `exclude`) (#31).
- Pages of combined documents can start on odd pages (`start: odd`) (#67).
- A ready-made button downloading the book a page is part of (`mkdocs_exporter.formats.pdf.buttons.book`).
- Headers and footers with placeholders (`header`, `footer`) (#84).
- Cover pages are Jinja templates, with or without the macros plugin (#50).
- Per-page documents have bookmarks and are tagged (accessibility).
- Unchanged documents are reused from a cache (`formats.pdf.cache`).
- `formats.pdf.serve` to generate documents while serving (the browser is kept open between rebuilds).
- `formats.pdf.browser.channel` and `formats.pdf.browser.delay` options (#81).
- `mkdocs-exporter-ignore` and `mkdocs-exporter-only` classes, for content of the website or of documents only (#33).
- `page-break`, `page-break-before` and `avoid-page-break` classes (#63).
- `MkDocsExporter.before` and `MkDocsExporter.after` hooks.
- Support for ProperDocs and for themes without dedicated support (#68).
- Distributions are published with their build provenance (PEP 740 attestations on PyPI).

### Changed

- Documents are printed by Chromium itself instead of the Paged.js polyfill: faster, with better CSS support (nesting, `@page` rules in media queries, different page sizes). Paged.js can still be loaded with `formats.pdf.scripts`.
- Requires Python 3.11+, MkDocs 1.6+ (#72) and Playwright 1.53+ (Chromium 138).
- Faster: pages are printed natively, about 2.4 times faster than with Paged.js (which was also inlined in every page), and opened as soon as they are loaded.
- Documents are rendered twice as many at a time as there are CPUs, up to 8, by default (`formats.pdf.concurrency`, 4 before).
- Combined documents are printed as a single document instead of rendering every page again and merging the documents: about 3 times faster on a 200-page website (3.4 s instead of 9.6 s), with page counters continuous in custom stylesheets too, identifiers of different pages kept apart (footnotes, tabs) and bookmarks pointing exactly at their headings.
- Pages are served to the browser by a local HTTP server: absolute paths, `srcset`, CSS `url()` and fetches resolve like on the website (#58, #62, #65).
- Pagination failures are reported immediately with the JavaScript error instead of timing out (#59, #79), and a failing page no longer prevents the others from being rendered.
- Documents are not generated by `mkdocs serve` by default (#78).
- Cover pages are no longer part of the website, nor processed as Markdown; the back cover comes after footnotes (#17).
- `formats.pdf.url` replaces the root of the website in links.
- The theme's scripts run in documents (e.g. Material's diagrams are rendered like on the website).
- The plugin no longer replaces the global asyncio event loop (#45, #47, #49).

### Fixed

- Download buttons link to the right document with `use_directory_urls: false` (#44, #60, #73).
- Page numbers of combined documents account for the actual size of removed covers (#66).
- Backgrounds of pages set by `@page` rules (e.g. a full-bleed cover's) are no longer hidden by the website's background, which is then left out of documents.
- Wide content and pages of different sizes no longer shrink every page of a document, with any theme; content printed on pages of another size (e.g. landscape pages for wide tables) is laid out with their width.
- Pages listed twice in the navigation, or skipped by dirty rebuilds, no longer break combined documents (#48, #51).
- Stylesheets excluded from the build are no longer rewritten (#85).
- `mailto:` and other non-HTTP links are preserved.
- The `metadata` of combined documents is honored.
- Scripts are injected even when no stylesheet is configured.
- The back cover is no longer broken when a page doesn't end with a blank line (#82).

### Deprecated

- `formats.pdf.aggregator`, replaced by `formats.pdf.books` (a list of combined documents).
- `data-decompose="true"`, replaced by the `mkdocs-exporter-only` class.

### Removed

- The bundled Paged.js (see the migration guide).
- Sass support: stylesheets must be plain CSS.
- The internal modules of v6 (see the migration guide).
