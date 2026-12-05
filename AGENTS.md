# AGENTS.md

Guidance for AI coding agents (and humans) working on this repository.

## Project

*MkDocs Exporter* is an MkDocs plugin (entry point `exporter`) that exports documentation pages to PDF.
Each page is printed by a headless Chromium driven by [Playwright](https://playwright.dev/python/),
using the browser's own CSS Paged Media support (page sizes, margin boxes, page counters, named pages).
Pages can also be combined into books, single PDF documents (with
[pypdf](https://pypdf.readthedocs.io/) for bookmarks and links). Paged.js is not bundled anymore: users
can load it through `formats.pdf.scripts` (documented recipe).

Supported hosts: MkDocs `>=1.6,<2` and [ProperDocs](https://github.com/ProperDocs/properdocs) (a MkDocs
1.x fork that runs MkDocs plugins unchanged). MkDocs 2.0 has no plugin API and Zensical silently ignores
third-party plugins, so neither is supported as a plugin host.

`mkdocs>=1.6,<2` stays a hard dependency in 7.x: plugin users install `mkdocs-exporter` alone. The core
doesn't import MkDocs, so a standalone command running without it (e.g. next to MkDocs 2.0) can ship the
core as a separate distribution that this one depends on, without breaking plugin users.

Websites built by Zensical are exported by the `mkdocs-exporter build` command (experimental,
`mkdocs_exporter/standalone/`), once they are built: it reads the plugin's options from the website's
configuration, the pages from the built website, their front matter from their sources, and rewrites the
pages like the plugin does (buttons, content meant for documents only). It refuses websites built by MkDocs
or ProperDocs (the plugin exports them).

## Commands

Tasks are run by [mise](https://mise.jdx.dev/) (`mise.toml`; `mise tasks` lists them), around uv: extra
arguments go to the command (e.g. `mise run test -m "not browser"`). `mise install` installs the other
tools (actionlint) at the versions of `mise.lock`, released a day ago or more (`minimum_release_age`):
`mise lock --bump` updates them.
uv leaves out Python packages uploaded in the last 24 hours (`exclude-newer` in `pyproject.toml`): a
release from today can't be added until tomorrow.

| Task | Command |
|---|---|
| Install dependencies | `mise run install` (`uv sync`) |
| Install the browser | `mise run browser` (`uv run playwright install --only-shell chromium`; add `--with-deps` on a fresh Linux/CI machine, as root) |
| Lint the code and the workflows | `mise run lint` (`uv run ruff format --check`, `actionlint`, `uv run ruff check`) |
| Format | `mise run format` (`uv run ruff check --fix`, `uv run ruff format`) |
| Type check | `mise run typecheck` (`uv run mypy`) |
| Tests | `mise run test` (`uv run pytest -n auto --dist loadscope`: about 30 s instead of 130 s; `-m "not browser"` to skip the end-to-end tests; `--cov` for coverage, which fails under 85 % without them) |
| Lint, type check and test | `mise run check` |
| Tests on ProperDocs | `MKDOCS_EXPORTER_TEST_PROPERDOCS=1 uv run --with properdocs --with properdocs-theme-mkdocs --with properdocs-theme-readthedocs pytest` |
| Build / serve the documentation | `mise run docs:build` / `mise run docs:serve`, with ProperDocs (`PDF=false` or `BOOKS=false` to speed things up) |
| Build the examples (documents and previews) | `mise run examples` (needs `pdftoppm`, from Poppler) |
| Build distributions | `mise run dist` (`uv build`) |

Set `NO_MKDOCS_2_WARNING=1` to silence the end-of-life banner Material for MkDocs prints on every build.

Before considering a change done, run the linter, the formatter check, the type checker and the tests
(`mise run check`).

## Repository layout

| Path | Contents |
|---|---|
| `mkdocs_exporter/core/` | **Engine-agnostic core** (must never import `mkdocs`, enforced by ruff `TID251`) |
| `core/document.py` | `Site` and `Document`: the plain data the core works on |
| `core/html.py` | HTML manipulation (BeautifulSoup + lxml), headings, link and resource URLs, a page's stylesheets and scripts |
| `core/css.py` | Stylesheets, parsed with tinycss2: URLs, identifiers, `@page` rules and their cascade, scoping |
| `core/server.py` | Loopback HTTP server exposing the built site (and in-memory pages) to the browser |
| `core/browser.py` | Playwright/Chromium: prints a URL to PDF, collects diagnostics |
| `core/preparation.py` | The HTML printed for a document (`Preparer`: covers, styles, scripts, table of contents), the content kept for books (`Prepared`) |
| `core/renderer.py` | Renders documents concurrently: prints, caches, refines (`Refinement`: second print); `Context`: what documents and books are rendered with |
| `core/exporter.py` | Orchestrates an export: server, browser, documents, then books |
| `core/books/printer.py` | Books (combined documents): `BookPrinter` assembles, prints, patches and finishes them |
| `core/books/assembly.py` | A book as a single HTML document: its parts, their resources, the shell |
| `core/books/urls.py`, `ids.py` | Parts' URLs made valid in the book, identifiers prefixed by part |
| `core/books/styles.py` | Named pages of books, `@page` rules of parts translated, styles scoped to parts |
| `core/books/layout.py` | The measurement of printed books: kept covers, blank pages, running heads, named pages |
| `core/books/outline.py` | The navigation of books: table of contents entries, bookmarks, destinations (pypdf) |
| `core/margins.py` | Headers and footers (`Margins`) compiled to CSS page margin boxes, running heads |
| `core/toc.py` | Printed tables of contents (entries from headings, Jinja template) |
| `core/themes/` | Theme adapters (`material`, `readthedocs`, generic fallback) |
| `core/resources/` | `pdf.js` (gets pages ready, reports readiness), `book.js` (measures combined documents), theme scripts, print CSS, TOC template |
| `core/runner.py` | Runs coroutines on an event loop owned by the exporter (`Loop`: kept across `serve` rebuilds) |
| `core/cache.py` | Cache of printed documents (`.cache/plugin/exporter`), checked against the resources they loaded |
| `mkdocs_exporter/plugin.py` | The MkDocs plugin (`exporter`): its events, the state of a build |
| `mkdocs_exporter/adapter.py` | MkDocs configuration, pages and navigation turned into core data (options, documents, books) |
| `mkdocs_exporter/covers.py` | Renders cover templates with Jinja (through mkdocs-macros when enabled) |
| `mkdocs_exporter/standalone/` | The `mkdocs-exporter` command (Zensical): `project.py` (configuration), `site.py` (built pages, navigation), `export.py` |
| `mkdocs_exporter/front_matter.py` | Per-page options: the `exporter` key of the front matter (schema, deprecated top-level keys) |
| `mkdocs_exporter/config.py`, `formats/pdf/config.py` | Configuration schema (MkDocs `config_options`) |
| `mkdocs_exporter/formats/pdf/buttons/` | Built-in buttons (`presets.py`: the `preset` of buttons) and the callables they use (`download`, `book`), also referenced from users' `mkdocs.yml` via `!!python/name:` |
| `tests/unit/`, `tests/integration/` | Unit tests; end-to-end tests building `tests/fixtures/site` (marker `browser`) |
| `docs/`, `mkdocs.yml`, `resources/`, `macros/`, `overrides/` | This project's own documentation site (it dogfoods the plugin) |
| `examples/` | Example projects shown by the documentation: `base.yml` and `content/` (the *Field Guide* website) are shared, each folder with a `mkdocs.yml` is a project. `build.py` builds them: `mise run examples` renders the previews of `docs/assets/images/examples/`, and the documentation's build publishes their documents (`macros/__init__.py`) |

## How it works

1. `on_startup` / `on_config`: the theme adapter is resolved and per-build state is reset (MkDocs keeps
   the plugin instance across `mkdocs serve` rebuilds because it defines `on_startup`). PDF documents are
   not generated while serving unless `formats.pdf.serve` is enabled; then the browser is kept open on a
   `Loop` thread until `on_shutdown` (with a fresh browser context for each build).
2. `on_nav` records the navigation (order, sections); `on_pre_page` declares `page.formats["pdf"]`.
3. `on_post_page`: the page's HTML is captured and its cover templates rendered (priority 100, before
   other plugins), then buttons are added to the website's HTML (priority -100).
4. `on_post_build` (priority -100, after other plugins wrote their files): the core `Exporter` starts a
   `Server` exposing the site directory and a `Browser`, and the `Renderer` prints every page
   concurrently. Each page's print HTML (covers, stylesheets, headers/footers, scripts) is served from
   memory at the page's own URL (with a query string), so relative URLs resolve. Unchanged documents are
   reused from the cache: the key is a fingerprint of the page and options (before preparing it), and an
   entry is valid while the same-origin resources the page loaded hash the same.
5. Each book is printed as a single HTML document (`core/books/`): the first page's shell holding
   one part per page (the page's content element, with its kept covers), reusing the content the
   renderer prepared for its document (`Outcome.prepared`, used by one book; only the shell is parsed again). Relative URLs become root-absolute, links to
   other parts anchors, identifiers (and radio groups) are prefixed by part (`p2-`); covers, the table
   of contents, blank pages and each part's content (for `{page_title}`) are on named pages, styles
   teleported by covers are translated (`@page :first` → covers' named page) and scoped (`@scope`) to
   their part when they differ. A draft print (`page_ranges="1"`: the whole document is laid out, only
   one page is painted) is measured by `book.js`; the `BookPrinter` patches the document (table of contents,
   blank pages for `start: odd`, `{section}` counter style) and prints it again, checking the final
   print's measurement (up to 3 times). Bookmarks are added with pypdf from that measurement, and named
   destinations are lowered by the top margin of their page.

**Browser contract** (see `core/resources/js/pdf.js`): `pdf.js` is the first script of the page (in the
head, before the website's scripts), its options in `window.__MKDOCS_EXPORTER__` (`delay`). It records
uncaught errors by phase (`loading`, `rendering`, `printing`, and `hook` for errors of the hooks, which
don't stop the rendering) in `window.__MKDOCS_EXPORTER_ERRORS__`, waits for the `load` event, fonts,
images, MathJax and the theme (`window.MkDocsExporterTheme.settle`), runs the
`window.MkDocsExporter.before/render/after` hooks, gives pages the body's font and marks the root when a
`@page` rule sets a background, then sets `body[mkdocs-exporter]` to `true` or `error` (the reason in
`window.__MKDOCS_EXPORTER_ERROR__`) and resolves `window.__MKDOCS_EXPORTER_READY__` (awaited by
`Browser.print` in a single round-trip). For books, `book.js` exposes the measurement of every print as
`window.__MKDOCS_EXPORTER_LAYOUT__` and applies patches with `window.__MKDOCS_EXPORTER_BOOK__.apply` (blank
pages), relying on `window.__MKDOCS_EXPORTER_PATCH__` of `pdf.js` (table of contents and generated styles,
also used to refine pages' documents).

**Layout data** of single documents comes from the printed PDF: hidden links to every heading make
Chromium create named destinations (`core/pdf.py:read_layout`). Combined documents are measured while
they are printed (`book.js`, from a `matchMedia('print')` listener: the print layout is live there, the
root element having one fragment per page). Features browsers lack are computed from a first print:
`{section}` running heads become a `@counter-style` with one symbol per page, tables of contents are
rendered with placeholder page numbers then filled (`Browser.print(refine=...)` patches the page and prints
again, until the patch is stable).
Requires Chromium 138 (Playwright 1.53): older versions don't expose the root element's page fragments.

Design decisions backed by measurements (don't revert them without measuring again):

- **Loopback HTTP server**, not Playwright routing (+55 % per page) nor `file://` (broken absolute paths,
  CORS, fetches).
- **Native printing, no Paged.js**: about 2.4x faster per page than Paged.js; missing
  features (running heads, TOC page numbers) are rebuilt from a measuring print.
- **Hide theme chrome with CSS**: removing it from the DOM breaks the theme's scripts. Exceptions:
  `Theme.removed` (Material's search box, whose index would otherwise be loaded by every page; Zensical's
  skip link target, an inline element starting the content: in books, it would get a page of its own after
  covers, named pages only applying to element boxes).
- **Prepare pages on the event loop**, not in a thread: BeautifulSoup work waits for the GIL in a thread
  (about 5x slower at concurrency 4). Preparing pages is now the main cost of a build.
- **Chromium shrinks every page** when anything overflows horizontally or when flex containers start on a
  page of another width: `base.css` gives `body > *` layout containment and lays out the ancestors of the
  content (marked `data-mkdocs-exporter-ancestor`) as static blocks, for any theme (content positioned out
  of the flow, like Read the Docs' `.wy-grid-for-nav`, loses margin boxes and the root's page fragments).
  Containment, not `overflow-x: clip`: a clipping element keeps the width of its first page, so content
  on landscape pages would be cut off at the width of portrait pages. Side effect: `body > *` contains
  fixed elements, which are only repeated on every page when they belong to the body itself.
- **The canvas hides page backgrounds**: when a `@page` rule sets a background, `pdf.js` marks the root
  and `base.css` makes `html`/`body` transparent in print. Their color isn't moved to pages: it can't be
  read in print media before printing (emulating print media races with `book.js`'s print listener, and
  Material's dark scheme prints on white). `pdf.js` also gives pages the body's font (margin boxes
  inherit from the root).
- **Combined documents are a single HTML document printed once**, not every page rendered again and
  merged with pypdf: on the 201-page project, 3.4 s instead of 9.6 s (6.4 s when parsing every page
  again: keeping the renderer's prepared content halves the cost); 2.3 s for 800 text-only pages against
  29 s for the per-page approach with Paged.js. The draft print costs a quarter to a third of a full
  one (0.9 s instead of 2.6 s for the 829 pages of the 201-page project, 2.8 s instead of 11.7 s for
  925 pages heavy with code); `@counter-style` with 5,000 symbols adds 2 % to a print.
  Native printing is superlinear beyond a few thousand pages (5,000 trivial pages: 6 s; 20,000: 180 s).
- **A change of named page starts a new page**, even for an empty box: `body` and each part are given the
  name of their first page and parts lose their pseudo-elements, else books get blank pages. Inline
  children of parts are wrapped in blocks for the same reason: anonymous boxes can't be given a page name.
- **Twice as many documents at a time as CPUs, up to 8**: rendering mostly waits for the browser (on 4 CPUs,
  13.3 s at 4 documents at a time, 11.4 s at 8); beyond 8, memory grows faster than speed (the browser peaked
  at 1.4 GiB at 8 and 2.4 GiB at 16, for 6 % less time on 28 CPUs).
- **`wait_until="load"`**: identical output to `networkidle`, about 35 % faster.
- Uncaught errors of the website's scripts are logged at debug level (they also happen on the website);
  errors in `MkDocsExporter` hooks and missing same-origin resources are warnings; only pagination failures
  and timeouts fail the build.

## Conventions

- Python `>=3.11.5`, PEP 8 enforced by `ruff format` (88 columns), imports sorted by ruff.
- Type hints on all new code; keep `mypy` clean.
- Docstrings on public classes and functions; no comments at the top of files (module docstrings, headers).
- Log through a module-level `logger = Logger("<area>")` (`mkdocs_exporter.logging`), which prefixes
  messages with `[mkdocs-exporter.<area>]`; `PluginError` messages carry the prefix themselves.
- Keep the core free of `mkdocs` imports: it is meant to be driven by other engines (a standalone
  command exports websites built by Zensical, see `standalone/`).
- Do not use `asyncio.get_event_loop()` / `asyncio.set_event_loop()`: the plugin runs inside other tools'
  processes (`mkdocs serve`, other plugins, notebooks).
- MkDocs reuses plugin instances across rebuilds (`mkdocs serve`): reset per-build state in `on_config` /
  `on_pre_build`, never in `__init__` alone.
- Keep these public surfaces stable (or deprecate them explicitly):
  - the `exporter` entry point, documented configuration keys and the options of the `exporter` front
    matter key (per-page options go there, never in top-level keys, which other tools may use);
  - the presets of buttons (`download`, `view`, `download-book`, `view-book`) and their defaults,
    `mkdocs_exporter.formats.pdf.buttons.download.*`, `...buttons.book.*` and `mkdocs_exporter.page.Page`;
  - the `window.MkDocsExporter` JavaScript hooks and the `mkdocs-exporter-*` CSS classes.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`,
  `refactor:`, `test:`, `build:`, `ci:`, `chore:`, `style:`); mark breaking changes with `!` and a
  `BREAKING CHANGE:` footer; reference issues with `Fixes #N` / `Refs #N`. The subjects of `feat`, `fix`
  and `perf` commits make the changelog (see [Releasing](#releasing)): write them for users.
- Formatting-only commits go into `.git-blame-ignore-revs`.

## Testing

- Unit tests (`tests/unit/`) cover pure logic; prefer them for anything in `core/` that doesn't need a
  browser.
- Integration tests (`tests/integration/`, marker `browser`) copy `tests/fixtures/site` and build it:
  `project.build(exporter={...}, **mkdocs_config)` merges options into the defaults of
  `tests/conftest.py`; `project.serve(builds=2, dirty=False)` reproduces `mkdocs serve` rebuilds;
  `project.write(path, content)` customizes the project first.
- `tests/integration/test_standalone.py` builds the fixture with Zensical (a dev dependency; skipped when
  missing) and runs the command in-process (`click.testing.CliRunner`).
- The example projects (`examples/`) are built by `tests/integration/test_examples.py`, which checks what the
  documentation says each one does: a new project needs a test, and `mise run examples` to refresh its previews.
- Inspect output with `site.pdf(path)` (`tests/support/pdf.py`): text per page, links, outline, metadata,
  images. Never compare PDF bytes (pypdf output isn't deterministic).
- A known, unfixed bug gets a test marked `@pytest.mark.xfail(reason="#N: ...")`; xfail is strict, so the
  fix must remove the marker.
- Browser tests are skipped when Chromium is missing, except on CI (`CI` set) where they fail.
- The `Newest dependencies` workflow (`.github/workflows/newest.yml`) runs the tests every Monday, and on
  demand, with every dependency at its newest version (uploaded a day ago or more): it catches changes of
  Zensical's output, which the command reads, or of Chromium before users do. Its summary lists the
  packages newer than `uv.lock`.

## Releasing

Releases are automated by [release-please](https://github.com/googleapis/release-please)
(`release-please-config.json`, `.release-please-manifest.json`) and the `Release` workflow; never bump
the version or tag by hand.

1. Every push to `master` updates a release pull request with the next version (from the Conventional
   Commits since the last release), `pyproject.toml`, `uv.lock` and `CHANGELOG.md`. Edit its changelog
   (and its description, the release notes) before merging it, as the last change: new commits rewrite it.
2. Merging it tags `v<version>` and creates a draft GitHub release. The workflow then builds the
   distributions once, attests their build provenance (`actions/attest`), publishes them to PyPI (trusted
   publishing, with PEP 740 attestations), attaches them to the release and publishes it. If a job fails,
   re-run the failed jobs of that run: the release is only created once.
3. A commit body with `Release-As: <version>` forces the next version (e.g. `Release-As: 7.0.0-rc.1`).
4. Release candidates: while `"versioning": "prerelease"` and `"prerelease": true` are set, versions are
   `x.y.z-rc.N` (`x.y.zrcN` on PyPI) and GitHub releases are marked as pre-releases. For the final
   version, remove both settings in a commit whose body has `Release-As: x.y.z`, and install instructions
   (README, getting started, migration guide, CI and Zensical guides, the banner of `overrides/main.html`) no
   longer ask for a pre-release: search for the version of the first release candidate (e.g. `7.0.0rc1`).
5. Release pull requests are opened with a GitHub App's token when the repository has the
   `RELEASE_APP_CLIENT_ID` variable and the `RELEASE_APP_PRIVATE_KEY` secret (an app with read and write
   access to contents, issues and pull requests), so that CI runs on them. Without it, the workflow's token
   is used and GitHub asks to approve the CI runs of those pull requests.
