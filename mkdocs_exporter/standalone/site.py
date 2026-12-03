from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from html.parser import HTMLParser
from itertools import takewhile
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import unquote, urljoin, urlsplit

from mkdocs.utils.meta import get_data
from mkdocs.utils.yaml import yaml_load

from mkdocs_exporter.core.books import NavNode
from mkdocs_exporter.core.html import HtmlDocument, headings
from mkdocs_exporter.logging import Logger
from mkdocs_exporter.standalone.project import Project, ProjectError

logger = Logger("pdf")

HEAD_ELEMENTS = frozenset(
    {
        "html",
        "head",
        "base",
        "link",
        "meta",
        "noscript",
        "script",
        "style",
        "template",
        "title",
    }
)
"""The elements of a page's head (any other one starts its body)."""

ORIGIN = "http://mkdocs-exporter.invalid/"
"""A placeholder origin to resolve the links between pages with."""


@dataclass
class Head:
    """What the head of a built page tells (see `head`)."""

    meta: dict[str, str] = field(default_factory=dict)
    """The content of its `<meta>` elements, by name (in lowercase)."""

    links: dict[str, str] = field(default_factory=dict)
    """The URL of its `<link>` elements, by relation (in lowercase): the first one,
    e.g. to the previous (`prev`) and next (`next`) pages of the navigation."""


class _EndOfHead(Exception):
    """Stops reading a page at the end of its head."""


class _HeadParser(HTMLParser):
    """Reads the `<meta>` and `<link>` elements of a page's head."""

    def __init__(self) -> None:
        super().__init__()

        self.head = Head()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag not in HEAD_ELEMENTS:
            raise _EndOfHead

        values = {name: value or "" for name, value in attrs}

        if tag == "meta" and values.get("name"):
            self.head.meta.setdefault(values["name"].lower(), values.get("content", ""))
        elif tag == "link" and "href" in values:
            for rel in values.get("rel", "").lower().split():
                self.head.links.setdefault(rel, values["href"])

    def handle_endtag(self, tag: str) -> None:
        if tag == "head":
            raise _EndOfHead


@dataclass
class Source:
    """The source file of a page."""

    src_uri: str
    """Its path, relative to the documentation directory."""


@dataclass
class BuiltPage:
    """A page of a built website."""

    file: Source
    url: str
    """Its URL, relative to the website's root (`guide/intro/`, or `guide/intro.html`)."""

    title: str | None
    """Its title, like with MkDocs: the one its navigation entry gives it, else the
    `title` of its front matter, else its first heading."""

    path: Path
    """Its HTML file."""

    html: str
    meta: dict[str, Any] = field(default_factory=dict)
    """Its front matter (with the defaults of `.meta.yml` files)."""

    sections: list[str] | None = field(default_factory=list)
    """The titles of the navigation sections holding it, from the outermost (`None`
    when the search index lacks it)."""

    formats: dict[str, dict[str, Any]] = field(default_factory=dict)
    """Its documents, by format, once exported (like the plugin's, see
    `mkdocs_exporter.page.Page`)."""

    @property
    def dest_uri(self) -> str:
        """Its HTML file, relative to the website's root."""

        return dest_uri(self.url)


def url_of(src_uri: str, use_directory_urls: bool) -> str:
    """The URL of the page built from a source file (like MkDocs and Zensical)."""

    path = PurePosixPath(src_uri)
    parent = "" if str(path.parent) == "." else f"{path.parent}/"

    if path.stem.lower() in ("index", "readme"):
        return parent if use_directory_urls else f"{parent}index.html"

    return (
        f"{parent}{path.stem}/" if use_directory_urls else f"{parent}{path.stem}.html"
    )


def dest_uri(url: str) -> str:
    """The HTML file of a page, relative to the website's root, from its URL."""

    return url + "index.html" if not url or url.endswith("/") else url


def head(html: str) -> Head:
    """What the head of a built page tells, whatever its markup (e.g. minified:
    unquoted attributes, in any order, without end tags)."""

    parser = _HeadParser()

    try:
        parser.feed(html)
        parser.close()
    except _EndOfHead:
        pass

    return parser.head


def generator(html: str) -> str | None:
    """The generator of a built page, as its `<meta name="generator">` tells (e.g.
    `zensical-0.1.2`)."""

    return head(html).meta.get("generator")


def pages(project: Project) -> list[BuiltPage]:
    """The pages of a built website that have a source file: in the order of the
    search index (the navigation's), then the ones it lacks (excluded from search, or
    all of them when search is disabled).

    Raises:
        ProjectError: When the website isn't built, or not by Zensical.
    """

    site_dir = project.site_dir

    if not (site_dir / "index.html").is_file():
        raise ProjectError(f"The website isn't built ('{site_dir}' has no home page)")

    sources = _sources(project)
    entries = _entries(project)
    rank = {url: index for index, url in enumerate(entries)}
    found: list[BuiltPage] = []

    for url in sorted(sources, key=lambda url: rank.get(url, len(rank))):
        src_uri = sources[url]
        path = site_dir / dest_uri(url)

        if not path.is_file():
            logger.info("'%s' has no built page ('%s'), skipped", src_uri, url)
            continue

        entry = entries.get(url, _Entry())
        html = path.read_text(encoding="utf-8")
        meta = _front_matter(project, src_uri)
        found.append(
            BuiltPage(
                file=Source(src_uri),
                url=url,
                title=entry.title or str(meta.get("title") or "") or _heading(html),
                path=path,
                html=html,
                meta=meta,
                sections=entry.sections,
            )
        )

    _check_generator(found)

    return found


def navigation(project: Project, built: list[BuiltPage]) -> list[NavNode] | None:
    """The navigation of a website: its configuration's, else the one its pages
    follow (`<link rel="next">`); `None` when neither is known."""

    by_source = {page.file.src_uri: page for page in built}

    if project.nav is not None:
        return _configured(project.nav, by_source)

    chain = _chain(built)

    return _sectioned(chain) if chain else None


def documents(nav: list[NavNode]) -> list[str]:
    """The source files of a navigation's pages, in order."""

    return list(dict.fromkeys(key for node in nav for key in node.documents()))


def _sources(project: Project) -> dict[str, str]:
    """The source files of the website, by the URL of their page (`index.md` wins
    over `README.md`, like with MkDocs)."""

    docs_dir = project.docs_dir
    sources: dict[str, str] = {}

    for file in sorted(docs_dir.rglob("*.md")):
        relative = file.relative_to(docs_dir)

        if any(part.startswith(".") for part in relative.parts):
            continue

        src_uri = relative.as_posix()
        url = url_of(src_uri, project.use_directory_urls)

        if url not in sources or file.stem.lower() == "index":
            sources[url] = src_uri

    return sources


@dataclass
class _Entry:
    """A built page, as the search index tells (nothing when it lacks the page)."""

    title: str | None = None
    """Its title in the navigation (the last of its `path`): the one its navigation
    entry gives it, else the `title` of its front matter, else its first heading."""

    sections: list[str] | None = None
    """The titles of the navigation sections holding it, from the outermost."""


def _entries(project: Project) -> dict[str, _Entry]:
    """The pages of the search index, by URL, in its order (none without one; Zensical
    writes an empty one when search is disabled)."""

    index = project.site_dir / "search.json"

    if not index.is_file():
        return {}

    entries: dict[str, _Entry] = {}

    for item in json.loads(index.read_text(encoding="utf-8")).get("items", []):
        location = str(item.get("location", ""))

        if "#" in location or location in entries:
            continue

        path = [str(title) for title in item.get("path") or []]
        entries[location] = _Entry(title=path[-1] if path else None, sections=path[:-1])

    return entries


def _heading(html: str) -> str | None:
    """The first heading of a built page (Zensical gives pages without one a heading
    made of their title)."""

    found = headings(HtmlDocument(html).body, identify=True)

    return next((heading.title for heading in found if heading.level == 1), None)


def _front_matter(project: Project, src_uri: str) -> dict[str, Any]:
    """The front matter of a source file, over the defaults of the `.meta.yml` files
    of its directories (when the `meta` plugin is enabled)."""

    path = project.docs_dir / src_uri
    _, meta = get_data(path.read_text(encoding="utf-8-sig"))
    meta_file = project.meta_file

    if meta_file is None:
        return meta

    defaults: dict[str, Any] = {}
    directory = project.docs_dir

    for part in ["", *PurePosixPath(src_uri).parent.parts]:
        directory = directory / part if part else directory
        file = directory / meta_file

        if file.is_file():
            with file.open(encoding="utf-8") as stream:
                data = yaml_load(stream) or {}

            if isinstance(data, Mapping):
                defaults = _merge(defaults, dict(data))

    return _merge(defaults, meta)


def _merge(base: dict[str, Any], overrides: Mapping[str, Any]) -> dict[str, Any]:
    """Merges front matter like the `meta` plugin: mappings key by key, lists put
    together, other values replaced."""

    result = dict(base)

    for key, value in overrides.items():
        current = result.get(key)

        if isinstance(value, Mapping) and isinstance(current, Mapping):
            result[key] = _merge(dict(current), value)
        elif isinstance(value, list) and isinstance(current, list):
            result[key] = [*current, *value]
        else:
            result[key] = value

    return result


def _check_generator(built: list[BuiltPage]) -> None:
    """Refuses websites built by MkDocs or ProperDocs, whose plugin exports them."""

    name = next((g for page in built if (g := generator(page.html))), None)

    if name is None:
        logger.warning("Unknown generator of the website, assumed to be Zensical")
    elif name.lower().startswith("mkdocs") or "properdocs" in name.lower():
        raise ProjectError(
            f"The website was built by {name.split(',')[0]}: list the plugin in "
            "'plugins' instead, it exports documents while building the website"
        )


def _configured(nav: list[Any], pages: Mapping[str, BuiltPage]) -> list[NavNode]:
    """The navigation of the configuration (`nav`): file paths, mappings of titles to
    file paths or URLs, and of titles to sections."""

    nodes: list[NavNode] = []

    for item in nav:
        title, value = (
            next(iter(item.items())) if isinstance(item, Mapping) else (None, item)
        )

        if isinstance(value, list):
            nodes.append(
                NavNode(title=str(title or ""), children=_configured(value, pages))
            )
        elif isinstance(value, str) and not urlsplit(value).scheme:
            page = pages.get(PurePosixPath(value).as_posix().lstrip("/"))

            if page is not None:
                nodes.append(
                    NavNode(
                        title=str(title or page.title or ""),
                        document=page.file.src_uri,
                    )
                )

    return nodes


def _chain(built: list[BuiltPage]) -> list[BuiltPage]:
    """The pages in the order of their `<link rel="next">` (from the page without a
    previous one); empty when pages don't link to each other."""

    by_url = {page.url: page for page in built}
    links: dict[str, dict[str, str]] = {}

    for page in built:
        relations = head(page.html).links
        links[page.url] = {
            rel: _resolve(relations[rel], page.url)
            for rel in ("prev", "next")
            if rel in relations
        }

    starts = [
        page
        for page in built
        if "next" in links[page.url] and "prev" not in links[page.url]
    ]

    if not starts:
        return []

    chain: list[BuiltPage] = []
    current: BuiltPage | None = starts[0]

    while current is not None and current not in chain:
        chain.append(current)
        current = by_url.get(links[current.url].get("next", "\0"))

    return chain


def _resolve(href: str, url: str) -> str:
    """The URL of a page, relative to the website's root, from a link of a page."""

    return unquote(urlsplit(urljoin(ORIGIN + url, href)).path).lstrip("/")


def _sectioned(chain: list[BuiltPage]) -> list[NavNode]:
    """A navigation tree from pages in order and the sections holding them."""

    nav: list[NavNode] = []

    for page, sections in zip(chain, _sections(chain), strict=True):
        nodes = nav

        for title in sections:
            section = nodes[-1] if nodes else None

            if (
                section is None
                or section.document is not None
                or section.title != title
            ):
                section = NavNode(title=title)
                nodes.append(section)

            nodes = section.children

        nodes.append(NavNode(title=page.title or "", document=page.file.src_uri))

    return nav


def _sections(chain: list[BuiltPage]) -> list[list[str]]:
    """The sections holding pages in order: the ones the search index gives, else the
    ones shared by the closest pages it knows before and after (the pages of a section
    follow each other, so sections stay in one piece)."""

    found: list[list[str]] = []
    unknown: list[int] = []
    previous: list[str] = []

    for page in chain:
        if page.sections is None:
            unknown.append(len(found))
            found.append([])
            continue

        for index in unknown:
            found[index] = _shared(previous, page.sections)

        unknown.clear()
        found.append(page.sections)
        previous = page.sections

    return found


def _shared(first: list[str], second: list[str]) -> list[str]:
    """The sections holding two pages, from the outermost."""

    same = takewhile(lambda pair: pair[0] == pair[1], zip(first, second, strict=False))

    return [title for title, _ in same]
