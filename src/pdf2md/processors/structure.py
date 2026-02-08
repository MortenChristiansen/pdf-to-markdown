"""Heading hierarchy detection and section splitting."""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Section:
    title: str
    level: int
    content: str
    children: list[Section] = field(default_factory=list)
    page_hint: int | None = None  # 1-indexed, if known


def normalize_headings(markdown: str) -> str:
    """Ensure heading levels start at 1 and have no gaps."""
    lines = markdown.split("\n")
    heading_re = re.compile(r"^(#{1,6})\s+(.+)$")

    # Find all heading levels used
    levels_used: set[int] = set()
    for line in lines:
        m = heading_re.match(line)
        if m:
            levels_used.add(len(m.group(1)))

    if not levels_used:
        return markdown

    # Build level mapping: compress gaps
    sorted_levels = sorted(levels_used)
    level_map = {old: new for new, old in enumerate(sorted_levels, start=1)}

    out: list[str] = []
    for line in lines:
        m = heading_re.match(line)
        if m:
            old_level = len(m.group(1))
            new_level = level_map[old_level]
            out.append(f"{'#' * new_level} {m.group(2)}")
        else:
            out.append(line)
    return "\n".join(out)


def split_sections(markdown: str, split_level: int = 2) -> list[Section]:
    """Split markdown into sections at the given heading level.

    Returns top-level sections. Content before the first heading at split_level
    goes into a section titled "_preamble".
    """
    lines = markdown.split("\n")
    heading_re = re.compile(r"^(#{1,6})\s+(.+)$")

    sections: list[Section] = []
    current_title = "_preamble"
    current_level = 0
    current_lines: list[str] = []

    def flush():
        content = "\n".join(current_lines).strip()
        if content or current_title != "_preamble":
            sections.append(Section(
                title=current_title,
                level=current_level,
                content=content,
            ))

    for line in lines:
        m = heading_re.match(line)
        if m and len(m.group(1)) <= split_level:
            flush()
            current_title = m.group(2).strip()
            current_level = len(m.group(1))
            current_lines = []
        else:
            current_lines.append(line)

    flush()
    return sections
