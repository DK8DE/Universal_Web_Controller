"""Liest Kapitel und Anker aus der HTML-Spezifikation, ohne Anforderungen zu erzeugen."""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from .io import read_text


class _TocParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.anchors: set[str] = set()
        self.headings: list[dict[str, str]] = []
        self._capture_tag: str | None = None
        self._capture_id = ""
        self._buffer: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = {key: value or "" for key, value in attrs}
        element_id = attributes.get("id", "")
        if element_id:
            self.anchors.add(element_id)
        if tag in {"script", "style", "svg"}:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in {"h2", "h3", "h4"}:
            self._capture_tag = tag
            self._capture_id = element_id
            self._buffer = []

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "svg"} and self._skip_depth:
            self._skip_depth -= 1
            return
        if self._capture_tag == tag:
            title = " ".join("".join(self._buffer).split())
            if title:
                self.headings.append(
                    {
                        "level": self._capture_tag,
                        "id": self._capture_id,
                        "title": title,
                    }
                )
            self._capture_tag = None
            self._capture_id = ""
            self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._skip_depth or self._capture_tag is None:
            return
        self._buffer.append(data)


def read_html_toc(path: Path) -> dict[str, Any]:
    parser = _TocParser()
    parser.feed(read_text(path))
    parser.close()
    return {
        "path": path.as_posix(),
        "anchors": sorted(parser.anchors),
        "headings": parser.headings,
    }
