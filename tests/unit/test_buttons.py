from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from mkdocs_exporter import adapter, front_matter
from mkdocs_exporter.core.html import HtmlDocument
from mkdocs_exporter.core.themes import Theme
from mkdocs_exporter.plugin import Plugin


def configure(tmp_path: Path, *buttons: dict[str, Any]) -> tuple[list, list]:
    """Validates buttons of the plugin's configuration: the errors, else the buttons."""

    config_file = tmp_path / "mkdocs.yml"
    config_file.touch()
    plugin = Plugin()
    errors, _ = plugin.load_config(
        {"buttons": list(buttons)}, config_file_path=str(config_file)
    )

    return errors, [] if errors else plugin.config.buttons


def page(pdf: bool = True, *books: str) -> SimpleNamespace:
    """A page at `guide/intro/`, with a PDF document and part of books (by URL)."""

    entries = [{"url": url, "path": "/site/" + url, "title": "Book"} for url in books]
    formats = {"pdf": {"url": "guide/intro/index.pdf", "books": entries}}

    return SimpleNamespace(
        url="guide/intro/", title="Intro", meta={}, formats=formats if pdf else {}
    )


def summary(buttons: list, page: Any) -> list[tuple[str, str, dict]]:
    """The title, icon and attributes of the enabled buttons of a page."""

    return [
        (button["title"], button["icon"], button["attributes"])
        for button in adapter.buttons(buttons, page)
    ]


def test_presets(tmp_path: Path) -> None:
    presets = ["download", "view", "download-book", "view-book"]
    _, buttons = configure(tmp_path, *({"preset": name} for name in presets))

    assert summary(buttons, page(True, "book.pdf")) == [
        (
            "Download as PDF",
            "material-file-download-outline",
            {"href": "index.pdf", "download": "Intro.pdf"},
        ),
        (
            "View as PDF",
            "material-file-move-outline",
            {"href": "index.pdf", "target": "_blank"},
        ),
        (
            "Download the book",
            "material-book-arrow-down-outline",
            {"href": "../../book.pdf", "download": "Book.pdf"},
        ),
        (
            "View the book",
            "material-book-arrow-right-outline",
            {"href": "../../book.pdf", "target": "_blank"},
        ),
    ]
    assert [title for title, _, _ in summary(buttons, page(True))] == [
        "Download as PDF",
        "View as PDF",
    ]
    assert summary(buttons, page(False)) == []


def test_presets_options_can_be_changed(tmp_path: Path) -> None:
    """Options replace the preset's, attributes are added to its own (`None` removes
    one), whether they are given or computed."""

    _, buttons = configure(
        tmp_path,
        {
            "preset": "view",
            "title": "Open",
            "attributes": {"class": "md-icon", "target": None},
        },
        {"preset": "download", "attributes": lambda page: {"data-url": page.url}},
        {"preset": "download-book", "enabled": False},
    )

    assert summary(buttons, page(True, "book.pdf")) == [
        (
            "Open",
            "material-file-move-outline",
            {"href": "index.pdf", "target": None, "class": "md-icon"},
        ),
        (
            "Download as PDF",
            "material-file-download-outline",
            {"href": "index.pdf", "download": "Intro.pdf", "data-url": "guide/intro/"},
        ),
    ]

    html = HtmlDocument("<main><h1>Intro</h1></main>")
    adapter.add_buttons(html, Theme(), adapter.buttons(buttons[:1], page(True)))
    link = html.select_one("main > a")

    assert link is not None
    assert link.attrs == {"title": "Open", "href": "index.pdf", "class": ["md-icon"]}


def test_buttons_of_your_own(tmp_path: Path) -> None:
    _, buttons = configure(tmp_path, {"title": "T", "icon": "material-star"})

    assert summary(buttons, page(False)) == [("T", "material-star", {})]


@pytest.mark.parametrize(
    ("button", "message"),
    [
        ({"icon": "material-star"}, "Sub-option 'title': Required configuration"),
        ({"title": "T"}, "Sub-option 'icon': Required configuration"),
        ({"preset": "book"}, "Sub-option 'preset': Expected one of"),
    ],
)
def test_invalid_buttons(tmp_path: Path, button: dict, message: str) -> None:
    errors, _ = configure(tmp_path, button)

    assert message in str(errors[0][1])


def test_pages_can_use_presets() -> None:
    parsed = front_matter.parse({"exporter": {"buttons": [{"preset": "view"}]}})

    assert summary(parsed.options.buttons, page(True)) == [
        (
            "View as PDF",
            "material-file-move-outline",
            {"href": "index.pdf", "target": "_blank"},
        ),
    ]
