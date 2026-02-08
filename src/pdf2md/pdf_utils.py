"""PyMuPDF wrappers for PDF introspection."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import fitz  # pymupdf


@dataclass
class TocEntry:
    level: int
    title: str
    page: int  # 1-indexed


@dataclass
class PdfInfo:
    path: Path
    page_count: int
    title: str
    author: str
    toc: list[TocEntry] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)


def get_pdf_info(path: Path) -> PdfInfo:
    """Extract metadata and TOC from a PDF."""
    doc = fitz.open(path)
    meta = doc.metadata or {}
    toc = [
        TocEntry(level=lvl, title=title, page=page)
        for lvl, title, page in doc.get_toc()
    ]
    info = PdfInfo(
        path=path,
        page_count=doc.page_count,
        title=meta.get("title", "") or path.stem,
        author=meta.get("author", ""),
        toc=toc,
        metadata={k: v for k, v in meta.items() if v},
    )
    doc.close()
    return info


def parse_page_range(spec: str, max_pages: int) -> list[int]:
    """Parse page range string like '1-5,10,15-20' into sorted list of 0-indexed page numbers."""
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            start, end = part.split("-", 1)
            start_i = max(1, int(start))
            end_i = min(max_pages, int(end))
            pages.update(range(start_i - 1, end_i))
        else:
            p = int(part)
            if 1 <= p <= max_pages:
                pages.add(p - 1)
    return sorted(pages)
