from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from mkdocs_exporter.formats.pdf.buttons import book, download
from mkdocs_exporter.helpers import resolve
from mkdocs_exporter.page import Page


@dataclass(frozen=True)
class Preset:
    """A built-in button (`preset` of buttons): the defaults of the options of the
    buttons using it."""

    title: str
    icon: str
    enabled: Callable[..., bool]
    """Is the button enabled for a page?"""

    attributes: Callable[..., dict[str, str]]
    """The attributes of the button's link, for a page."""


@dataclass(frozen=True)
class Attributes:
    """The attributes of a preset's link, updated by those of a button using it (a
    `None` value removes an attribute)."""

    preset: Callable[..., dict[str, str]]
    overrides: Mapping[str, Any] | Callable[..., Mapping[str, Any]]

    def __call__(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        return {
            **self.preset(*args, **kwargs),
            **resolve(self.overrides, *args, **kwargs),
        }


def _view(page: Page, **kwargs: Any) -> dict[str, str]:
    """The attributes of a button opening the page's PDF document in a new tab."""

    return {"href": download.href(page, **kwargs), "target": "_blank"}


def _view_book(page: Page, **kwargs: Any) -> dict[str, str]:
    """The attributes of a button opening the first book including the page in a new
    tab."""

    return {"href": book.href(page, **kwargs), "target": "_blank"}


PRESETS: dict[str, Preset] = {
    "download": Preset(
        title="Download as PDF",
        icon="material-file-download-outline",
        enabled=download.enabled,
        attributes=download.attributes,
    ),
    "view": Preset(
        title="View as PDF",
        icon="material-file-move-outline",
        enabled=download.enabled,
        attributes=_view,
    ),
    "download-book": Preset(
        title="Download the book",
        icon="material-book-arrow-down-outline",
        enabled=book.enabled,
        attributes=book.attributes,
    ),
    "view-book": Preset(
        title="View the book",
        icon="material-book-arrow-right-outline",
        enabled=book.enabled,
        attributes=_view_book,
    ),
}
"""The built-in buttons, by name."""
