"""Tests for cleanup processor."""

from pdf2md.processors.cleanup import (
    collapse_blank_lines,
    join_broken_paragraphs,
    strip_headers_footers,
)


def test_strip_headers_footers_pattern():
    md = "Page 1\n\nContent here\n\nPage 2\n\nMore content\n\nPage 3"
    result = strip_headers_footers(md, patterns=[r"^Page \d+$"])
    assert "Page 1" not in result
    assert "Content here" in result


def test_strip_headers_footers_auto():
    lines = ["HEADER"] * 5 + ["Actual content"] + ["FOOTER"] * 5
    md = "\n".join(lines)
    result = strip_headers_footers(md)
    assert "HEADER" not in result
    assert "FOOTER" not in result
    assert "Actual content" in result


def test_join_broken_paragraphs():
    md = "This is a sentence that was\nbroken across two lines."
    result = join_broken_paragraphs(md)
    assert "that was broken across" in result


def test_join_preserves_headings():
    md = "# Heading\n\nParagraph text."
    result = join_broken_paragraphs(md)
    assert "# Heading" in result


def test_join_preserves_lists():
    md = "- item one\n- item two\n- item three"
    result = join_broken_paragraphs(md)
    assert result == md


def test_collapse_blank_lines():
    md = "a\n\n\n\n\n\nb"
    result = collapse_blank_lines(md)
    assert result == "a\n\n\nb"
