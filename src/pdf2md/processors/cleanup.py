"""Markdown cleanup: header/footer stripping, paragraph joining."""

from __future__ import annotations

import re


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
            line = line.rstrip() + " " + lines[i].lstrip()

        out.append(line)
        i += 1

    return "\n".join(out)


def collapse_blank_lines(markdown: str) -> str:
    """Reduce runs of 3+ blank lines to 2."""
    return re.sub(r"\n{4,}", "\n\n\n", markdown)


def clean(markdown: str, header_patterns: list[str] | None = None) -> str:
    """Run all cleanup passes."""
    md = strip_headers_footers(markdown, header_patterns)
    md = join_broken_paragraphs(md)
    md = collapse_blank_lines(md)
    return md
