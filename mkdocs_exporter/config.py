from collections.abc import Callable
from typing import cast

from mkdocs.config import config_options as c
from mkdocs.config.base import Config as BaseConfig
from mkdocs.config.base import ConfigErrors, ConfigWarnings, ValidationError

from mkdocs_exporter.formats.pdf.buttons.presets import PRESETS, Attributes
from mkdocs_exporter.formats.pdf.config import Config as PDFFormatConfig


class FormatsConfig(BaseConfig):
    """The formats of documents (`formats`)."""

    pdf = c.SubConfig(PDFFormatConfig)
    """PDF documents."""


CALLABLE = cast(type, Callable)
"""Any callable (`typing` special forms are not types for type checkers)."""


class ButtonConfig(BaseConfig):
    """A button added at the top of pages (`buttons[]`): a built-in one (`preset`),
    whose options can be changed, or one of your own. Each option can be a callable
    computing it from the page."""

    preset = c.Optional(c.Choice(tuple(PRESETS)))
    """A built-in button, giving the other options their defaults: `download` and
    `view` (download the page's PDF document, or open it in a new tab),
    `download-book` and `view-book` (the same for the first book including the
    page)."""

    enabled = c.Optional(c.Type((bool, CALLABLE)))
    """Is the button enabled? Always by default; with a preset, when the page has a
    PDF document (`download`, `view`) or is part of a book (`download-book`,
    `view-book`)."""

    title = c.Optional(c.Type((str, CALLABLE)))
    """The button's title (its tooltip with Material for MkDocs, its text with other
    themes), required without a preset."""

    icon = c.Optional(c.Type((str, CALLABLE)))
    """The name of a Material for MkDocs icon (e.g. `material-file-download-outline`),
    required without a preset; other themes don't show icons."""

    attributes = c.Optional(c.Type((dict, CALLABLE)))
    """Attributes of the button's link (e.g. `href`, `target`, `download`; `class`
    replaces the theme's classes), added to those of the preset (`null` removes
    one)."""

    def validate(self) -> tuple[ConfigErrors, ConfigWarnings]:
        """Validates the options, giving the unset ones the defaults of the preset."""

        failed, warnings = super().validate()

        if failed:
            return failed, warnings

        if self["preset"] is None:
            self["enabled"] = True if self["enabled"] is None else self["enabled"]
            self["attributes"] = self["attributes"] or {}
            failed = [
                (key, ValidationError("Required configuration not provided."))
                for key in ("title", "icon")
                if self[key] is None
            ]

            return failed, warnings

        preset = PRESETS[self["preset"]]

        for key in ("enabled", "title", "icon"):
            if self[key] is None:
                self[key] = getattr(preset, key)

        attributes = self["attributes"]
        self["attributes"] = (
            preset.attributes
            if attributes is None
            else Attributes(preset.attributes, attributes)
        )

        return failed, warnings


class LoggingConfig(BaseConfig):
    """The messages logged by the plugin (`logging`)."""

    level = c.Choice(["debug", "info", "warning", "error", "critical"], default="info")
    """The log level."""


class Config(BaseConfig):
    """The options of the plugin (`plugins: - exporter:`)."""

    theme = c.Optional(c.Theme(default=None))
    """The theme whose adjustments are applied to documents (the website's theme by
    default), e.g. `material` for a theme derived from Material for MkDocs."""

    formats = c.SubConfig(FormatsConfig)
    """The formats of documents."""

    buttons = c.ListOfItems(c.SubConfig(ButtonConfig), default=[])
    """Buttons added at the top of every page."""

    logging = c.SubConfig(LoggingConfig)
    """The messages logged by the plugin."""
