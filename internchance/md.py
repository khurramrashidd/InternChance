"""Tiny, safe Markdown: everything is escaped first, then only bold, bullets and paragraphs come back."""

from __future__ import annotations

import re

from markupsafe import Markup, escape


def render(text: str) -> Markup:
    out, items = [], []

    def flush() -> None:
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()

    for raw in str(text or "").splitlines():
        line = str(escape(raw.strip()))
        line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
        line = re.sub(r"(?<!\w)\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"\1", line)
        m = re.match(r"^(?:[-•*]|\d{1,2}[.)])\s+(.*)$", line)
        if m:
            items.append(m.group(1))
            continue
        flush()
        if line:
            h = re.match(r"^#{1,6}\s+(.*)$", line)
            out.append(f"<p><b>{h.group(1)}</b></p>" if h else f"<p>{line}</p>")
    flush()
    return Markup("".join(out))
