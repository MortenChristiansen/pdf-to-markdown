"""Markdown cleanup: header/footer stripping, paragraph joining, artifact removal."""

from __future__ import annotations

import re


def strip_images(markdown: str) -> str:
    """Remove entire image reference lines."""
    return re.sub(r"^!\[.*?\]\(.*?\)\s*$", "", markdown, flags=re.MULTILINE)


def strip_heading_formatting(markdown: str) -> str:
    """Remove bold/italic wrapping from heading text.

    `### *Foo*` → `### Foo`, `### **Foo**` → `### Foo`, etc.
    Only strips when the entire heading text is wrapped.
    """
    return re.sub(
        r"^(#{1,6}\s+)\*{1,3}(.+?)\*{1,3}\s*$",
        r"\1\2",
        markdown,
        flags=re.MULTILINE,
    )


def strip_page_numbers(markdown: str) -> str:
    """Remove italic-wrapped bare page numbers like *24*."""
    return re.sub(r"^\*\d+\*\s*$", "", markdown, flags=re.MULTILINE)


def strip_chapter_headings(markdown: str) -> str:
    """Remove standalone chapter title headings and 'Table of' fragments."""
    # Chapter One, Chapter Two, ... Chapter 10, etc.
    md = re.sub(
        r"^#{1,6}\s+Chapter\s+(?:One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|\d+)\s*$",
        "",
        markdown,
        flags=re.MULTILINE | re.IGNORECASE,
    )
    # "Table of" (orphaned from "Table of Contents" split across pages)
    md = re.sub(r"^#{1,6}\s+Table of\s*$", "", md, flags=re.MULTILINE)
    return md


def strip_stray_blockquotes(markdown: str) -> str:
    """Remove blockquote lines that are artifacts rather than intentional quotes.

    Handles:
    - `> ` lines continuing a hyphenated word from previous line (dehyphenate+join)
    - Lines starting with `> ` whose unquoted text also appears within ±5 lines
    - Orphan nested `> > ` lines
    """
    lines = markdown.split("\n")
    to_remove: set[int] = set()

    for i, line in enumerate(lines):
        stripped = line.strip()

        # Orphan nested blockquotes
        if stripped.startswith("> > "):
            to_remove.add(i)
            continue

        if stripped.startswith("> ") and not stripped.startswith("> > "):
            unquoted = stripped[2:].strip()
            if not unquoted:
                continue

            # Blockquote continuing a hyphenated word — dehyphenate and join
            # Look back past blank lines to find the hyphenated source
            for back in range(i - 1, max(-1, i - 4), -1):
                if back < 0:
                    break
                prev = lines[back].rstrip()
                if not prev:
                    continue
                if prev.endswith("-"):
                    lines[back] = prev[:-1] + unquoted
                    to_remove.add(i)
                    break
                break  # non-empty, non-hyphenated — stop looking
            if i in to_remove:
                continue

            # Duplicated content nearby
            window = lines[max(0, i - 5): i] + lines[i + 1: i + 6]
            for neighbor in window:
                if unquoted in neighbor.strip():
                    to_remove.add(i)
                    break

    return "\n".join(line for i, line in enumerate(lines) if i not in to_remove)


def strip_headers_footers(markdown: str, patterns: list[str] | None = None) -> str:
    """Remove repeating header/footer lines matching given patterns.

    If no patterns provided, auto-detect lines that appear 3+ times.
    """
    lines = markdown.split("\n")

    if patterns:
        compiled = [re.compile(p) for p in patterns]
        return "\n".join(
            line for line in lines
            if not any(p.search(line) for p in compiled)
        )

    # Auto-detect: find non-empty lines appearing 3+ times
    from collections import Counter
    counts = Counter(line.strip() for line in lines if line.strip())
    repeats = {text for text, count in counts.items() if count >= 3 and len(text) < 100}

    if not repeats:
        return markdown

    return "\n".join(
        line for line in lines
        if line.strip() not in repeats
    )


def join_broken_paragraphs(markdown: str) -> str:
    """Join lines that were broken mid-sentence by PDF extraction.

    Heuristic: if a line doesn't end with sentence-ending punctuation,
    a heading marker, a list marker, a blank line, or a table pipe,
    join it with the next non-blank line.
    """
    lines = markdown.split("\n")
    out: list[str] = []

    ends_sentence = re.compile(r"[.!?:;)\]\"']$|^\s*$|^#{1,6}\s|^[-*+]\s|^\d+\.\s|^\|")
    is_structural = re.compile(r"^#{1,6}\s|^[-*+]\s|^\d+\.\s|^>\s|^\||\s*```")

    i = 0
    while i < len(lines):
        line = lines[i]

        # Don't touch structural lines
        if is_structural.match(line) or not line.strip():
            out.append(line)
            i += 1
            continue

        # Accumulate continuation lines
        while (
            i + 1 < len(lines)
            and not ends_sentence.search(line.rstrip())
            and lines[i + 1].strip()
            and not is_structural.match(lines[i + 1])
        ):
            i += 1
            # Dehyphenate: "villag-" + "ers" → "villagers"
            if line.rstrip().endswith("-"):
                line = line.rstrip()[:-1] + lines[i].lstrip()
            else:
                line = line.rstrip() + " " + lines[i].lstrip()

        out.append(line)
        i += 1

    return "\n".join(out)


def collapse_blank_lines(markdown: str) -> str:
    """Reduce runs of 3+ blank lines to 2."""
    return re.sub(r"\n{4,}", "\n\n\n", markdown)


def clean(markdown: str, header_patterns: list[str] | None = None) -> str:
    """Run all cleanup passes."""
    md = strip_images(markdown)
    md = strip_heading_formatting(md)
    md = strip_chapter_headings(md)
    md = strip_page_numbers(md)
    md = strip_headers_footers(md, header_patterns)
    md = join_broken_paragraphs(md)
    md = collapse_blank_lines(md)
    md = strip_stray_blockquotes(md)
    return md
