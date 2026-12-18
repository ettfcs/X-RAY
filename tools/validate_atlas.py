#!/usr/bin/env python3
"""Static architecture atlas QA: asset paths, SVG XML, editable sources and an index.
Actual browser rendering, pan/zoom, interactivity and remote URL availability remain NOT_RUN.
"""

from __future__ import annotations
import argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, unquote
import xml.etree.ElementTree as ET


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for name in ("href", "src", "data-src"):
            if a.get(name):
                self.links.append(a[name])


def validate(root: Path):
    errors = []
    warnings = [
        "Browser rendering, interaction, zoom/search and external links are NOT_RUN by this static checker."
    ]
    root = root.resolve()
    if not root.is_dir():
        return ["Atlas directory not found"], warnings
    index = root / "index.html"
    if not index.is_file():
        errors.append("Missing index.html")
    if not (root / "master-map.svg").is_file():
        warnings.append(
            "master-map.svg not present; verify actual master diagram linked elsewhere"
        )
    editable = (
        list(root.rglob("*.mmd"))
        + list(root.rglob("*.dot"))
        + list(root.rglob("*.drawio"))
    )
    if not editable:
        errors.append("No editable diagram source (.mmd, .dot or .drawio)")
    svgs = list(root.rglob("*.svg"))
    for svg in svgs:
        try:
            ET.parse(svg)
        except ET.ParseError as e:
            errors.append(f"Invalid SVG XML {svg.relative_to(root)}: {e}")
    for html in root.rglob("*.html"):
        parser = Links()
        try:
            parser.feed(html.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as e:
            errors.append(f"Unreadable HTML {html}: {e}")
            continue
        for uri in parser.links:
            p = urlparse(uri)
            if p.scheme in ("http", "https", "data", "mailto", "javascript"):
                continue
            if p.scheme and p.scheme != "file":
                continue
            if not p.path:
                continue
            target = (html.parent / unquote(p.path)).resolve()
            if not target.is_relative_to(root):
                warnings.append(
                    f"Link exits atlas directory: {html.relative_to(root)} -> {uri} (check source/sidecar intent)"
                )
                continue
            if not target.is_file():
                errors.append(f"Broken local link {html.relative_to(root)} -> {uri}")
    # SVG-linked references via xlink:href and href
    for svg in svgs:
        try:
            r = ET.parse(svg).getroot()
        except ET.ParseError:
            continue
        for e in r.iter():
            for k, v in e.attrib.items():
                if (
                    k.endswith("href")
                    and v
                    and not v.startswith(("#", "http:", "https:", "data:"))
                ):
                    target = (svg.parent / v.split("#")[0]).resolve()
                    if target.is_relative_to(root) and not target.is_file():
                        errors.append(f"Broken SVG link {svg.relative_to(root)} -> {v}")
    return errors, warnings


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("atlas_dir", type=Path)
    a = p.parse_args()
    errors, warnings = validate(a.atlas_dir)
    for msg in errors:
        print("ERROR:", msg)
    for msg in warnings:
        print("NOTE:", msg)
    print("STATIC ATLAS CHECK:", "FAIL" if errors else "PASS", "errors=", len(errors))
    raise SystemExit(1 if errors else 0)
