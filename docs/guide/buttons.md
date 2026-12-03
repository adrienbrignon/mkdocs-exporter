---
exporter:
  buttons:
    - title: I'm Feeling Lucky
      icon: material-star-outline
      attributes:
        class: md-content__button md-icon md-icon-spin
        href: https://www.youtube.com/watch?v=dQw4w9WgXcQ
        target: _blank
---

# Buttons

You can define custom buttons at the top of your pages.

!!! example "Try it out"

    A custom button is featured on this page, check it out!  
    You can find its configuration [below](#adding-buttons-to-a-specific-page).

With Material for MkDocs, buttons are icons next to the theme's own buttons (`icon` names a Material icon, `title` is its tooltip).
With the `readthedocs` theme and other themes, buttons are links showing their `title`, without icon.
A `class` attribute replaces the theme's classes.

## Adding built-in buttons

Built-in buttons (`preset`) download the PDF document of the page, or open it in a new tab, and do the same for the first [book](books.md) including the page:

=== "`mkdocs.yml`"

    ```yaml
    plugins:
      - exporter:
          buttons:
            - preset: download
            - preset: view
            - preset: download-book
            - preset: view-book
    ```

=== "`zensical.toml`"

    ```toml
    [[project.plugins.exporter.buttons]]
    preset = "download"

    [[project.plugins.exporter.buttons]]
    preset = "view"

    [[project.plugins.exporter.buttons]]
    preset = "download-book"

    [[project.plugins.exporter.buttons]]
    preset = "view-book"
    ```

| Preset | Link | Title | Icon |
|---|---|---|---|
| `download` | Downloads the page's document, named after the page's title | Download as PDF | `material-file-download-outline` |
| `view` | Opens the page's document in a new tab | View as PDF | `material-file-move-outline` |
| `download-book` | Downloads the first book including the page, named after the book's title (`metadata.title`, the site's name by default) | Download the book | `material-book-arrow-down-outline` |
| `view-book` | Opens the first book including the page in a new tab | View the book | `material-book-arrow-right-outline` |

Pages without a PDF document don't get the buttons of their document, nor pages outside of books those of books.

The options of a button replace those of its preset, and its `attributes` are added to the preset's (`null` removes one):

=== "`mkdocs.yml`"

    ```yaml
    plugins:
      - exporter:
          buttons:
            - preset: download-book
              title: Download the documentation
            - preset: view
              attributes:
                target: null # (1)!
    ```

    1. Opens the document in the same tab.

=== "`zensical.toml`"

    ```toml
    [[project.plugins.exporter.buttons]]
    preset = "download-book"
    title = "Download the documentation"
    ```

## Defining a dynamic button

Any option of a button can be computed by a Python function, called with the page.
Built-in buttons use those of `mkdocs_exporter.formats.pdf.buttons.download` (the page's document) and `mkdocs_exporter.formats.pdf.buttons.book` (the first book including the page): `enabled`, `href`, `download` and `attributes`.
The books including a page are listed by `page.formats["pdf"]["books"]` (each with its `url`, relative to the website's root, and its `title`).

For instance, a button opening an issue about the page:

=== "`my_module/buttons.py`"

    ```python
    from urllib.parse import urlencode

    from mkdocs_exporter.page import Page


    def href(page: Page, **kwargs) -> str:
        """A link opening an issue about the page."""

        return "https://github.com/example/docs/issues/new?" + urlencode(
            {"title": f"Feedback on {page.title}"}
        )
    ```

=== "`mkdocs.yml`"

    ```yaml
    plugins:
      - exporter:
          buttons:
            - title: Report an issue
              icon: material-bug-outline
              attributes:
                href: !!python/name:my_module.buttons.href
                target: _blank
    ```

The module has to be importable when MkDocs reads its configuration: install it, or build your website with `PYTHONPATH=.` (e.g. `PYTHONPATH=. mkdocs build`, or `$env:PYTHONPATH = "."` first in PowerShell) when it sits next to `mkdocs.yml`.
With [Zensical](../how-to/zensical.md), Python functions can only be given in `mkdocs.yml`, and the module has to be importable by `mkdocs-exporter build` too.

## Adding buttons to a specific page

Pages can add buttons of their own with `exporter.buttons` in their [front matter](../reference/front-matter.md), besides those of the configuration.

Here's how it's configured for this page:

```yaml
---
{% set button = page.meta.exporter.buttons[0] -%}

exporter:
  buttons:
    - title: {{ button.title }}
      icon: {{ button.icon }}
      attributes:
        class: {{ button.attributes.class }}
        href: {{ button.attributes.href }}
        target: {{ button.attributes.target }}
---

# {{ page.title }}
```
