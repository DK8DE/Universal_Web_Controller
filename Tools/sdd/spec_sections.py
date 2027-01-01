"""Liest Text und Bilder einzelner Spec-Abschnitte, ohne Anforderungen zu erzeugen."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import Any

OPEN_RE = re.compile(r"<(section|h2|h3|h4)\b([^>]*)>", re.IGNORECASE)
ID_RE = re.compile(r"""\bid\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
BOUNDARY_RE = re.compile(r"</section\b|<section\b|<h([234])\b", re.IGNORECASE)
HEADING_TEXT_RE = re.compile(r"<h[234]\b[^>]*>(.*?)</h[234]>", re.IGNORECASE | re.DOTALL)
TAG_RE = re.compile(r"<[^>]+>")
LEVEL = {"h2": 2, "h3": 3, "h4": 4}


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def _plain_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    parser.close()
    return " ".join("".join(parser.parts).split())


def _heading_title(fragment: str, fallback: str) -> str:
    match = HEADING_TEXT_RE.search(fragment)
    if not match:
        return fallback
    title = TAG_RE.sub("", match.group(1))
    return " ".join(title.split()) or fallback


def extract_section(html: str, anchor: str) -> dict[str, Any] | None:
    for match in OPEN_RE.finditer(html):
        id_match = ID_RE.search(match.group(2))
        if not id_match or id_match.group(1) != anchor:
            continue
        tag = match.group(1).lower()
        if tag == "section":
            close = html.lower().find("</section>", match.end())
            body = html[match.end() : close if close >= 0 else len(html)].strip()
            title = _heading_title(body, anchor)
            return {
                "anchor": anchor,
                "title": title,
                "html": body,
                "text": _plain_text(body),
                "has_images": "<svg" in body.lower() or "<img" in body.lower() or "<figure" in body.lower(),
            }

        level = LEVEL[tag]
        close = html.lower().find(f"</{tag}>", match.end())
        title_html = html[match.end() : close] if close >= 0 else ""
        title = " ".join(TAG_RE.sub("", title_html).split()) or anchor
        cursor = close + len(tag) + 3 if close >= 0 else match.end()
        end = len(html)
        for boundary in BOUNDARY_RE.finditer(html, cursor):
            token = boundary.group(0).lower()
            if token.startswith("</section") or token.startswith("<section"):
                end = boundary.start()
                break
            next_level = int(boundary.group(1))
            if next_level <= level:
                end = boundary.start()
                break
        body = html[match.start() : end].strip()
        return {
            "anchor": anchor,
            "title": title,
            "html": body,
            "text": _plain_text(body),
            "has_images": "<svg" in body.lower() or "<img" in body.lower() or "<figure" in body.lower(),
        }
    return None


def collect_spec_refs(item: dict[str, Any]) -> list[dict[str, str]]:
    refs: list[dict[str, str]] = []
    seen: set[str] = set()
    for ref in item.get("spec_refs", []):
        anchor = str(ref.get("anchor") or "").strip()
        if not anchor or anchor in seen:
            continue
        seen.add(anchor)
        refs.append({"chapter": str(ref.get("chapter") or ""), "anchor": anchor})
    return refs
