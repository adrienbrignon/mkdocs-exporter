import sys
from collections.abc import Iterator

import pytest

from mkdocs_exporter.core.themes import (
    MaterialTheme,
    ReadTheDocsTheme,
    Theme,
    get_theme,
    material,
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


@pytest.fixture
def without_material(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Material for MkDocs can't be imported."""

    monkeypatch.setitem(sys.modules, "material.extensions.emoji", None)
    material._markdown.cache_clear()

    yield

    material._markdown.cache_clear()


@pytest.mark.usefixtures("without_material")
def test_icons_of_zensical_without_material() -> None:
    pytest.importorskip("zensical_ui")

    theme = MaterialTheme()

    assert material._markdown() is None
    assert (theme.icon("material-file-download-outline") or "").startswith("<svg")
    assert (theme.icon(":fontawesome-solid-file:") or "").startswith("<svg")
    assert theme.icon("material-does-not-exist") is None
    assert theme.icon("../../templates/base") is None


def test_icons_only_zensical_ships() -> None:
    pytest.importorskip("zensical_ui")

    assert (MaterialTheme().icon("lucide-file-down") or "").startswith("<svg")
