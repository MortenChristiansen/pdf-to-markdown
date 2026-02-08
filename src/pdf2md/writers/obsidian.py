"""Obsidian vault writer: split files, frontmatter, MOC, wikilinks."""

from __future__ import annotations

import re
from pathlib import Path

from ..processors.structure import Section


def _slugify(text: str) -> str:
    """Convert title to filesystem-safe name."""
    s = re.sub(r"[^\w\s-]", "", text)
    s = re.sub(r"[\s]+", "-", s.strip())
    return s or "untitled"


def _frontmatter(source: str, section: Section, chapter: str | None = None) -> str:
    """Generate YAML frontmatter."""
    lines = ["---"]
    lines.append(f'source: "{source}"')
    if chapter:
        lines.append(f'chapter: "{chapter}"')
    lines.append(f'section: "{section.title}"')
    lines.append("---")
    return "\n".join(lines)


def _build_moc(source: str, sections: list[Section]) -> str:
    """Build Map of Content file with wikilinks."""
    lines = [
        "---",
        f'source: "{source}"',
        "type: moc",
        "---",
        "",
        f"# {Path(source).stem}",
        "",
    ]

    for i, sec in enumerate(sections):
        if sec.title == "_preamble":
            continue
        prefix = f"{i:02d}-"
        slug = _slugify(sec.title)
        name = f"{prefix}{slug}"
        indent = "  " * max(0, sec.level - 1)
        lines.append(f"{indent}- [[{name}|{sec.title}]]")

    return "\n".join(lines) + "\n"


def _inject_wikilinks(content: str, known_titles: set[str]) -> str:
    """Replace plain-text references to known section titles with [[wikilinks]]."""
    for title in sorted(known_titles, key=len, reverse=True):
        # Only link if not already inside a wikilink or heading
        pattern = re.compile(
            r"(?<!\[\[)(?<!#\s)" + re.escape(title) + r"(?!\]\])",
            re.IGNORECASE,
        )
        content = pattern.sub(f"[[{_slugify(title)}|{title}]]", content, count=1)
    return content


def write_obsidian(
    sections: list[Section],
    output_dir: Path,
    source_name: str,
    *,
    wikilink: bool = True,
) -> list[Path]:
    """Write sections as an Obsidian vault structure. Returns list of written files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    known_titles = {s.title for s in sections if s.title != "_preamble"}

    # Write MOC
    moc_path = output_dir / "_MOC.md"
    moc_path.write_text(_build_moc(source_name, sections))
    written.append(moc_path)

    for i, sec in enumerate(sections):
        if sec.title == "_preamble" and not sec.content.strip():
            continue

        prefix = f"{i:02d}-"
        slug = _slugify(sec.title)
        filename = f"{prefix}{slug}.md"

        body = sec.content
        if wikilink:
            body = _inject_wikilinks(body, known_titles - {sec.title})

        fm = _frontmatter(source_name, sec)
        full = f"{fm}\n\n{body}\n"

        file_path = output_dir / filename
        file_path.write_text(full)
        written.append(file_path)

    return written
