from __future__ import annotations

import re
from functools import cache
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from bs4 import BeautifulSoup

from mkdocs_exporter.core.html import HtmlDocument
from mkdocs_exporter.core.themes.base import Theme


class MaterialTheme(Theme):
    """The `material` theme."""

    name = "material"
    hidden = (
        ".md-sidebar.md-sidebar--primary",
        ".md-sidebar.md-sidebar--secondary",
        "header.md-header",
        ".md-container > nav",
        "nav.md-tags",
    )
    # Without its search box, Material doesn't load the search index in every document
    # (the index grows with the website: loading it in every page is quadratic).
    # Zensical starts the content with the target of its "skip to content" link: in
    # books, this inline element would get a page of its own after covers (named pages
    # only apply to element boxes, see `books.styles.structure`).
    removed = ('[data-md-component="search"]', "#__skip")
    content = "article.md-content__inner"
    stylesheet = "material.css"
    script = "material.js"

    def button(
        self, document: HtmlDocument, title: str, icon: str, attributes: dict[str, str]
    ) -> None:
        """Inserts a button next to Material's own content buttons."""

        attrs = {"title": title, "class": "md-content__button md-icon", **attributes}
        button = document.soup.new_tag("a", attrs=attrs)
        svg = self.icon(icon) or self.icon("material-progress-question")

        if svg is not None:
            button.append(BeautifulSoup(svg, "html.parser"))

        tags = document.select_one("nav.md-tags")

        if tags is not None:
            tags.insert_after(button)
        else:
            self.content_element(document).insert(0, button)

    def icon(self, name: str) -> str | None:
        """Returns the SVG markup of a Material icon (e.g. `material-file-download`),
        from Material for MkDocs, else from Zensical (without Material for MkDocs, or
        for its own icons, e.g. `lucide-file-down`)."""

        name = name.strip(":")
        svg = _material_icon(name)

        if svg is None:
            path = _zensical_icon(name)
            svg = None if path is None else path.read_text(encoding="utf-8")

        return svg


def _material_icon(name: str) -> str | None:
    """The SVG markup of an icon of Material for MkDocs, when it is installed."""

    markdown = _markdown()

    if markdown is None:
        return None

    from material.extensions.emoji import to_svg

    try:
        element = to_svg(
            "twemoji", f":{name}:", None, None, None, None, None, {}, markdown
        )
    except KeyError:
        return None

    return None if element is None else str(element.text)


@cache
def _zensical_icon(name: str) -> Path | None:
    """The file of an icon Zensical ships, when it is installed: icon sets are
    directories, the dashes of a name separating them from the icon's file name (e.g.
    `fontawesome-solid-file` is `fontawesome/solid/file.svg`)."""

    try:
        from zensical_ui import get_theme_dir
    except ImportError:
        return None

    if not re.fullmatch(r"[\w-]+", name):
        return None

    return _icon_file(Path(get_theme_dir()) / ".icons", name)


def _icon_file(directory: Path, name: str) -> Path | None:
    """The file of an icon in a directory of icon sets (see `_zensical_icon`)."""

    file = directory / f"{name}.svg"

    if file.is_file():
        return file

    for index, character in enumerate(name):
        if character == "-" and (directory / name[:index]).is_dir():
            found = _icon_file(directory / name[:index], name[index + 1 :])

            if found is not None:
                return found

    return None


@cache
def _markdown() -> Any:
    """A stand-in for the Python-Markdown instance Material's emoji generator expects."""

    try:
        from material.extensions.emoji import twemoji
    except ImportError:
        return None

    class Stash:
        def store(self, value: Any) -> Any:
            return value

    return SimpleNamespace(
        htmlStash=Stash(),
        inlinePatterns={"emoji": SimpleNamespace(emoji_index=twemoji({}, None))},
    )
