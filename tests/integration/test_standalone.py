from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from click.testing import CliRunner, Result

from mkdocs_exporter.core.html import HtmlDocument
from mkdocs_exporter.standalone.cli import main
from tests.support.pdf import OutlineItem, PdfDocument

pytest.importorskip("zensical")

pytestmark = pytest.mark.browser

FIXTURE = Path(__file__).parent.parent / "fixtures" / "site"

EXPORTER = """
plugins:
  - exporter:
      formats:
        pdf:
          stylesheets: [pdf.css]
          covers: {front: covers/front.html, back: covers/back.html}
          books:
            - output: book.pdf
              covers: none
              toc: {enabled: true}
"""


def titles(items: list[OutlineItem]) -> list[Any]:
    """The titles of bookmarks, with those of their children."""

    return [[i.title, titles(i.children)] if i.children else i.title for i in items]


class Website:
    """A copy of the fixture project, built by Zensical."""

    def __init__(self, path: Path, config: str = "mkdocs.yml") -> None:
        shutil.copytree(FIXTURE, path)

        self.path = path
        self.config = path / config

    def write(self, path: str, content: str) -> None:
        target = self.path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def build(self, engine: str = "zensical") -> None:
        subprocess.run(
            [sys.executable, "-m", engine, "build", "-f", str(self.config)],
            check=True,
            capture_output=True,
            cwd=self.path,
        )

    def export(self, *args: str) -> Result:
        return CliRunner().invoke(main, ["build", "-f", str(self.config), *args])

    def pdfs(self) -> list[str]:
        site = self.path / "site"

        return sorted(p.relative_to(site).as_posix() for p in site.rglob("*.pdf"))

    def pdf(self, path: str) -> PdfDocument:
        return PdfDocument(self.path / "site" / path)

    def html(self, path: str) -> str:
        return (self.path / "site" / path).read_text(encoding="utf-8")


@pytest.fixture
def website(tmp_path: Path) -> Website:
    website = Website(tmp_path / "project")
    website.write(
        "mkdocs.yml", (FIXTURE / "mkdocs.yml").read_text(encoding="utf-8") + EXPORTER
    )

    return website


def test_documents_and_books_of_a_zensical_website(website: Website) -> None:
    website.build()
    result = website.export()

    assert result.exit_code == 0, result.output
    assert website.pdfs() == [
        "book.pdf",
        "guide/advanced/index.pdf",
        "guide/intro/index.pdf",
        "index.pdf",
        "reference/index.pdf",
    ]

    intro = website.pdf("guide/intro/index.pdf")
    book = website.pdf("book.pdf")

    assert intro.count("FRONT-COVER") == 1
    assert "TAB-TWO-MARKER" in intro.text
    assert titles(book.outline) == [
        "Home",
        [
            "Guide",
            [
                ["Introduction", ["Lorem"]],
                ["Advanced", [["Deep dive", ["Sub section"]], "Another section"]],
            ],
        ],
        "Reference",
    ]
    assert "Table of contents" in book.pages_text[0]


def test_books_keep_the_covers_of_pages_without_blank_pages(website: Website) -> None:
    """Zensical starts the content of pages with the target of its "skip to content"
    link (`#__skip`), which got a page of its own after covers and the table of
    contents."""

    config = website.config.read_text(encoding="utf-8")
    website.write("mkdocs.yml", config.replace("covers: none", "covers: book"))
    website.build()

    assert website.export().exit_code == 0

    pages = website.pdf("book.pdf").pages_text
    covers = [i for i, text in enumerate(pages) if "FRONT-COVER" in text]
    toc = next(i for i, text in enumerate(pages) if "Table of contents" in text)

    # `pdf.css` prints the page number on every page: blank pages hold nothing else.
    assert [text for text in pages if re.fullmatch(r"\s*\d+ / \d+\s*", text)] == []
    assert len(covers) == 4
    assert toc == covers[0] + 1
    assert "Home" in pages[toc + 1]

    headings = ["Introduction", "Advanced", "Reference"]

    for cover, heading in zip(covers[1:], headings, strict=True):
        assert heading in pages[cover + 1], heading


def test_content_meant_for_documents_only(website: Website) -> None:
    website.write(
        "docs/reference.md",
        '# Reference\n\n<div id="target"></div>\n\n'
        '<p class="mkdocs-exporter-only">ONLY-MARKER</p>\n\n'
        '<span data-mkdocs-exporter-teleport="#target">TELEPORT-MARKER</span>\n',
    )
    website.build()

    assert website.export().exit_code == 0

    html = website.html("reference/index.html")

    assert "ONLY-MARKER" in website.pdf("reference/index.pdf").text
    assert "ONLY-MARKER" not in html
    assert 'id="target"><span>TELEPORT-MARKER</span>' in html

    again = website.export()

    assert again.exit_code == 1
    assert "already exported" in again.output


def test_front_matter_and_meta_files(website: Website) -> None:
    config = website.config.read_text(encoding="utf-8")
    website.write("mkdocs.yml", config.replace("plugins:\n", "plugins:\n  - meta\n", 1))
    website.write("docs/guide/.meta.yml", "exporter:\n  pdf:\n    enabled: false\n")
    website.write(
        "docs/reference.md",
        "---\nexporter: {pdf: {covers: {enabled: false}}}\n---\n\n# Reference\n",
    )
    website.build()

    assert website.export().exit_code == 0
    assert website.pdfs() == ["book.pdf", "index.pdf", "reference/index.pdf"]
    assert website.pdf("reference/index.pdf").count("FRONT-COVER") == 0


@pytest.mark.parametrize("minify", [False, True])
def test_zensical_toml(tmp_path: Path, minify: bool) -> None:
    """Without `nav`, documents follow the navigation of the built pages (minified or
    not: unquoted attributes), titled like in the navigation."""

    website = Website(tmp_path / "project", config="zensical.toml")
    website.write(
        "zensical.toml",
        "[project]\nsite_name = 'Fixture'\nsite_url = 'https://example.org/docs/'\n"
        "use_directory_urls = false\n\n"
        f"[project.plugins.minify]\nminify_html = {str(minify).lower()}\n\n"
        "[project.plugins.exporter.formats.pdf]\n"
        "books = [{ output = 'book.pdf', covers = 'none' }]\n",
    )
    website.write(
        "docs/reference.md",
        "---\ntitle: Short reference\n---\n\n# Reference\n\nPlain reference page.\n",
    )
    website.build()
    result = website.export()

    assert result.exit_code == 0, result.output
    assert "Unknown generator" not in result.output
    assert ("<link rel=next" in website.html("index.html")) is minify
    assert website.pdfs() == [
        "book.pdf",
        "guide/advanced.pdf",
        "guide/intro.pdf",
        "index.pdf",
        "reference.pdf",
    ]
    outline = website.pdf("book.pdf").outline

    assert [item.title for item in outline] == ["Home", "Short reference", "Guide"]
    assert [item.title for item in outline[2].children] == ["Advanced", "Introduction"]
    assert website.pdf("reference.pdf").metadata["/Title"] == "Short reference"


@pytest.mark.parametrize(
    ("config", "front_matter", "outline"),
    [
        # Between pages the search index knows, outside of sections.
        ("", "---\nsearch:\n  exclude: true\n---\n\n", ["Home", "Reference", "Guide"]),
        # Zensical writes an empty index: books have no sections.
        (
            "[project.plugins.search]\nenabled = false\n\n",
            "",
            ["Home", "Reference", "Advanced", "Introduction"],
        ),
    ],
    ids=["excluded", "disabled"],
)
def test_pages_missing_from_the_search_index(
    tmp_path: Path, config: str, front_matter: str, outline: list[str]
) -> None:
    """Pages excluded from search, or all of them when search is disabled, are
    exported, and books don't stop before them."""

    website = Website(tmp_path / "project", config="zensical.toml")
    website.write(
        "zensical.toml",
        "[project]\nsite_name = 'Fixture'\nuse_directory_urls = false\n\n"
        f"{config}[project.plugins.exporter.formats.pdf]\n"
        "books = [{ output = 'book.pdf', covers = 'none' }]\n",
    )
    website.write(
        "docs/reference.md", f"{front_matter}# Reference\n\nPlain reference page.\n"
    )
    website.build()
    result = website.export()

    assert result.exit_code == 0, result.output
    assert "Unknown generator" not in result.output
    assert website.pdfs() == [
        "book.pdf",
        "guide/advanced.pdf",
        "guide/intro.pdf",
        "index.pdf",
        "reference.pdf",
    ]
    assert [item.title for item in website.pdf("book.pdf").outline] == outline


def buttons(website: Website, path: str) -> dict[str, list[str | None]]:
    """The buttons of a page (with an icon): their link and downloaded file, by title;
    checks that they link to files of the website."""

    found: dict[str, list[str | None]] = {}

    for link in HtmlDocument(website.html(path)).select("a.md-content__button"):
        href = str(link.get("href"))

        if link.find("svg") is None:
            continue
        if "://" not in href:
            assert (website.path / "site" / path).parent.joinpath(href).is_file(), href

        found[str(link["title"])] = [href, link.get("download")]

    return found


@pytest.mark.parametrize("minify", [False, True])
def test_buttons(tmp_path: Path, minify: bool) -> None:
    """Built-in buttons, and those of pages, are added to the pages of the website,
    once."""

    website = Website(tmp_path / "project", config="zensical.toml")
    presets = ["download", "view", "download-book", "view-book"]
    website.write(
        "zensical.toml",
        "[project]\nsite_name = 'Fixture'\nuse_directory_urls = false\n\n"
        f"[project.plugins.minify]\nminify_html = {str(minify).lower()}\n\n"
        "[project.plugins.exporter.formats.pdf]\n"
        "books = [{ output = 'pdf/book.pdf', covers = 'none' }]\n\n"
        + "".join(
            f"[[project.plugins.exporter.buttons]]\npreset = '{name}'\n\n"
            for name in presets
        ),
    )
    website.write(
        "docs/reference.md",
        "---\nexporter:\n  pdf: {enabled: false}\n  buttons:\n"
        "    - title: Report an issue\n      icon: lucide-bug\n"
        "      attributes: {href: 'https://example.org/issues'}\n"
        "---\n\n# Reference\n",
    )
    website.build()
    result = website.export()

    assert result.exit_code == 0, result.output
    assert buttons(website, "guide/intro.html") == {
        "Download as PDF": ["intro.pdf", "Introduction.pdf"],
        "View as PDF": ["intro.pdf", None],
        "Download the book": ["../pdf/book.pdf", "Fixture.pdf"],
        "View the book": ["../pdf/book.pdf", None],
    }
    assert buttons(website, "reference.html") == {
        "Report an issue": ["https://example.org/issues", None]
    }
    assert 'target="_blank"' in website.html("index.html")
    assert website.export().exit_code == 1


def test_buttons_of_mkdocs_yml(website: Website) -> None:
    """Buttons of `mkdocs.yml` can use Python objects: those the command can't import
    are left out (here, a module next to the configuration, which Zensical imports
    from the current directory, unlike the command)."""

    config = website.config.read_text(encoding="utf-8")
    callables = "!!python/name:mkdocs_exporter.formats.pdf.buttons.download"
    website.write("my_buttons.py", "def href(page, **kwargs):\n    return '/'\n")
    website.write(
        "mkdocs.yml",
        config + "      buttons:\n        - title: Download\n"
        "          icon: material-file-download-outline\n"
        f"          enabled: {callables}.enabled\n"
        f"          attributes: {callables}.attributes\n"
        "        - title: Local\n          icon: material-star\n"
        "          attributes:\n            href: !!python/name:my_buttons.href\n",
    )
    website.build()
    result = website.export()

    assert result.exit_code == 0, result.output
    assert "Can't resolve '!!python/name:my_buttons.href'" in result.output
    assert buttons(website, "guide/intro/index.html") == {
        "Download": ["index.pdf", "Introduction.pdf"]
    }


def test_websites_built_by_mkdocs_are_refused(website: Website) -> None:
    website.write("mkdocs.yml", (FIXTURE / "mkdocs.yml").read_text(encoding="utf-8"))
    website.build("mkdocs")
    result = website.export()

    assert result.exit_code == 1
    assert "list the plugin in 'plugins' instead" in result.output
    assert website.pdfs() == []


def test_strict_mode_fails_on_warnings(website: Website) -> None:
    config = website.config.read_text(encoding="utf-8")
    website.write(
        "mkdocs.yml",
        config.replace("        pdf:\n", "        pdf:\n          serve: true\n"),
    )
    website.build()
    result = website.export("--strict")

    assert result.exit_code == 1
    assert "Aborted with 1 warning(s) in strict mode" in result.output
