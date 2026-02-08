"""Tests for structure processor."""

from pdf2md.processors.structure import normalize_headings, split_sections


def test_normalize_headings_compresses_gaps():
    md = "## Title\n\ntext\n\n#### Sub\n\nmore"
    result = normalize_headings(md)
    assert result == "# Title\n\ntext\n\n## Sub\n\nmore"


def test_normalize_headings_noop_when_contiguous():
    md = "# Title\n\n## Sub\n\n### Subsub"
    assert normalize_headings(md) == md


def test_normalize_headings_no_headings():
    md = "just plain text\nno headings"
    assert normalize_headings(md) == md


def test_split_sections_basic():
    md = "# Intro\n\nHello\n\n## Chapter 1\n\nText 1\n\n## Chapter 2\n\nText 2"
    sections = split_sections(md, split_level=2)
    assert len(sections) == 3
    assert sections[0].title == "Intro"
    assert sections[1].title == "Chapter 1"
    assert sections[1].content == "Text 1"
    assert sections[2].title == "Chapter 2"


def test_split_sections_preamble():
    md = "Some preamble text\n\n## First Section\n\ncontent"
    sections = split_sections(md, split_level=2)
    assert sections[0].title == "_preamble"
    assert "preamble text" in sections[0].content
    assert sections[1].title == "First Section"


def test_split_sections_preserves_subsections():
    md = "## Top\n\ntext\n\n### Sub\n\nsub text"
    sections = split_sections(md, split_level=2)
    assert len(sections) == 1
    assert "### Sub" in sections[0].content
