from pathlib import Path

import pytest

from mkdocs_exporter.core.document import Document, Site
from mkdocs_exporter.core.html import HtmlDocument
from mkdocs_exporter.core.preparation import Preparer
from mkdocs_exporter.core.renderer import RenderOptions
from mkdocs_exporter.core.themes import (
    MaterialTheme,
    ReadTheDocsTheme,
    Theme,
    get_theme,
)


@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("material", MaterialTheme),
        ("materialx", MaterialTheme),
        ("readthedocs", ReadTheDocsTheme),
        ("mkdocs", Theme),
        (None, Theme),
    ],
)
def test_get_theme(name: str | None, kind: type[Theme]) -> None:
    assert type(get_theme(name)) is kind


def test_material_icons() -> None:
    pytest.importorskip("material")

    assert (MaterialTheme().icon("material-file-download-outline") or "").startswith(
        "<svg"
    )
    assert MaterialTheme().icon("material-does-not-exist") is None


def test_material_removes_the_target_of_zensical_skip_link() -> None:
    """Zensical starts the content of pages with it: an inline element, which would
    start a page of its own after the covers of pages in books."""

    theme = MaterialTheme()
    html = HtmlDocument(
        '<body><div data-md-component="skip"><a href="#__skip" class="md-skip">Skip'
        '</a></div><article class="md-content__inner md-typeset">'
        '<a id="__skip" tabindex="-1"></a><h1>Title</h1></article></body>'
    )
    content = theme.content_element(html)

    Preparer(Site(Path(".")), theme, RenderOptions()).prepare_content(
        html, content, Document(id="a.md", url="a/", path="a/index.pdf"), set()
    )

    assert html.select("#__skip") == []
    assert html.select("a.md-skip")
    assert content.find("h1") is not None
