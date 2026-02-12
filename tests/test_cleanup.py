"""Tests for cleanup processor."""

from pdf2md.processors.cleanup import (
    collapse_blank_lines,
    join_broken_paragraphs,
    strip_chapter_headings,
    strip_heading_formatting,
    strip_headers_footers,
    strip_images,
    strip_page_numbers,
    strip_stray_blockquotes,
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


# --- New tests ---


def test_strip_images():
    md = "Some text\n![alt](image.png)\nMore text"
    result = strip_images(md)
    assert "![" not in result
    assert "Some text" in result
    assert "More text" in result


def test_strip_images_consecutive():
    md = "Before\n![a](1.png)\n![b](2.png)\n![c](3.png)\nAfter"
    result = strip_images(md)
    assert "![" not in result
    assert "Before" in result
    assert "After" in result


def test_strip_heading_formatting_italic():
    md = "### *Foo*"
    result = strip_heading_formatting(md)
    assert result == "### Foo"


def test_strip_heading_formatting_bold():
    md = "### **Foo**"
    result = strip_heading_formatting(md)
    assert result == "### Foo"


def test_strip_heading_formatting_preserves_inline():
    md = "### The *Great* War"
    result = strip_heading_formatting(md)
    assert result == "### The *Great* War"


def test_strip_page_numbers():
    md = "Some text\n*24*\nMore text\n*some italic text*"
    result = strip_page_numbers(md)
    assert "*24*" not in result
    assert "*some italic text*" in result
    assert "Some text" in result


def test_strip_chapter_headings():
    md = "### Chapter Two\n\n### Chapter Two: Details\n\n## Chapter 5"
    result = strip_chapter_headings(md)
    assert "### Chapter Two\n" not in result
    assert "### Chapter Two: Details" in result
    assert "## Chapter 5" not in result


def test_strip_stray_blockquotes():
    md = "Some duplicated text\n> Some duplicated text\nMore content"
    result = strip_stray_blockquotes(md)
    assert "> Some duplicated text" not in result
    assert "Some duplicated text" in result
    assert "More content" in result
