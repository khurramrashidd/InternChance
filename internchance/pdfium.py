"""PDF pages to PNG, and PDF text, with pypdfium2 (Apache-2.0 / BSD-3-Clause), which allows commercial use.
PDFium is not thread-safe, so every call takes one lock."""

from __future__ import annotations

import io
import threading

_lock = threading.Lock()


def first_page_png(data: bytes, width_px: int = 1200) -> bytes:
    import pypdfium2

    with _lock:
        doc = pypdfium2.PdfDocument(data)
        try:
            page = doc[0]
            image = page.render(scale=width_px / page.get_width()).to_pil().convert("RGB")
            page.close()
        finally:
            doc.close()
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def text_and_links(data: bytes, max_pages: int) -> tuple[list[str], list[str]]:
    """Text of each page and the web links on it. Raises PermissionError for a password-protected file."""
    import ctypes

    import pypdfium2
    import pypdfium2.raw as raw

    pages, links = [], []
    with _lock:
        try:
            doc = pypdfium2.PdfDocument(data)
        except pypdfium2.PdfiumError as exc:
            if "password" in str(exc).lower():
                raise PermissionError("locked") from exc
            raise
        try:
            for i in range(min(len(doc), max_pages)):
                page = doc[i]
                text = page.get_textpage()
                pages.append(text.get_text_range().replace("\r\n", "\n").replace("\r", "\n"))
                text.close()
                pos, link = ctypes.c_int(0), raw.FPDF_LINK()
                while raw.FPDFLink_Enumerate(page, pos, link):
                    action = raw.FPDFLink_GetAction(link)
                    size = raw.FPDFAction_GetURIPath(doc, action, None, 0) if action else 0
                    if size > 1:
                        buf = ctypes.create_string_buffer(size)
                        raw.FPDFAction_GetURIPath(doc, action, buf, size)
                        links.append(buf.value.decode("utf-8", errors="replace"))
                page.close()
        finally:
            doc.close()
    return pages, links
