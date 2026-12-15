"""Build a public gallery of standalone dbt Charts HTML snapshots."""

from __future__ import annotations

import argparse
import html
import posixpath
import re
from contextlib import ExitStack
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import yaml
from jinja2 import Environment, FileSystemLoader

from dbt_charts.agent_api import ProjectSession
from dbt_charts.cli.filesystem_project import FilesystemProject

ROOT = Path(__file__).resolve().parents[1]
SOURCE_URL = "https://github.com/dataface-demo/dundersign_metricflow"


class SnapshotLinks(HTMLParser):
    def __init__(self, text: str, current: Path, boards: set[str]) -> None:
        super().__init__(convert_charrefs=False)
        self.current = current
        self.boards = boards
        self.offsets = [0]
        for line in text.splitlines(keepends=True):
            self.offsets.append(self.offsets[-1] + len(line))
        self.edits: list[tuple[int, int, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        href = dict(attrs).get("href")
        if href is None or href.startswith("#"):
            return
        parts = urlsplit(href)
        if parts.scheme or parts.netloc:
            return
        slug = (
            parts.path.lstrip("/")
            if parts.path.startswith("/")
            else posixpath.normpath(str(self.current.parent / parts.path))
        )
        if slug.endswith(".html"):
            slug = slug.removesuffix(".html")
        if not parts.query and (slug in self.boards or parts.path == "/"):
            destination = "index.html" if parts.path == "/" else f"{slug}.html"
            relative = posixpath.relpath(destination, str(self.current.parent))
            target = urlunsplit(("", "", relative, "", parts.fragment))
            changed = [
                (key, target if key == "href" else value) for key, value in attrs
            ]
        else:
            changed = [
                (key, value)
                for key, value in attrs
                if key not in {"href", "title", "tabindex", "aria-disabled"}
            ]
            changed.extend(
                [
                    ("aria-disabled", "true"),
                    ("tabindex", "-1"),
                    ("title", "Run locally to use filters and query-dependent links."),
                ]
            )
        replacement = (
            "<a"
            + "".join(
                f" {key}"
                if value is None
                else f' {key}="{html.escape(value, quote=True)}"'
                for key, value in changed
            )
            + ">"
        )
        original = self.get_starttag_text()
        assert original is not None
        line, column = self.getpos()
        start = self.offsets[line - 1] + column
        self.edits.append((start, start + len(original), replacement))


def build_site(project: Path, output: Path, rendered_dir: Path | None = None) -> None:
    paths = sorted(
        path for path in (project / "charts").rglob("*.yml") if path.name != "meta.yml"
    )
    if not paths:
        raise ValueError(f"No boards found under {project / 'charts'}")
    slugs = {
        path.relative_to(project / "charts").with_suffix("").as_posix()
        for path in paths
    }
    template = Environment(
        loader=FileSystemLoader(Path(__file__).parent), autoescape=True
    ).get_template("site.html.j2")
    listing: list[dict[str, str]] = []
    output.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        session = (
            stack.enter_context(ProjectSession.from_project(FilesystemProject(project)))
            if rendered_dir is None
            else None
        )
        for path in paths:
            relative = path.relative_to(project / "charts").with_suffix(".html")
            if rendered_dir is not None:
                text = (rendered_dir / relative).read_text()
            else:
                assert session is not None
                board = session.project.path(
                    path.relative_to(project).as_posix()
                ).read_board(named=True)
                result = session.render_board(
                    board, format="html", standalone=True, use_cache=False
                )
                if result.status != "ok" or not isinstance(result.data, str):
                    raise RuntimeError(
                        f"Could not render {path}: {result.validation_errors or result.chart_errors or result.board_error}"
                    )
                text = result.data
            links = SnapshotLinks(text, relative, slugs)
            links.feed(text)
            links.close()
            for start, end, replacement in reversed(links.edits):
                text = text[:start] + replacement + text[end:]
            body = re.search(r"<body\b[^>]*>", text, flags=re.IGNORECASE)
            if body is None:
                raise ValueError(f"HTML export has no body: {path}")
            banner = template.render(
                home=posixpath.relpath("index.html", str(relative.parent)),
                source=SOURCE_URL,
            )
            text = text[: body.end()] + banner + text[body.end() :]
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
            title = yaml.safe_load(path.read_text())["title"]
            listing.append(
                {
                    "url": relative.as_posix(),
                    "title": title,
                    "group": relative.parent.as_posix(),
                }
            )
    (output / "index.html").write_text(
        template.render(boards=listing, source=SOURCE_URL)
    )
    (output / ".nojekyll").touch()
    print(f"Built {len(listing)} public board snapshots at {output.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "--rendered-dir",
        type=Path,
        help="Reuse previously verified HTML exports, rooted at their charts directory",
    )
    arguments = parser.parse_args()
    build_site(ROOT, arguments.output, arguments.rendered_dir)
