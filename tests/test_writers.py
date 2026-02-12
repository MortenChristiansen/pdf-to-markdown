"""Tests for writers."""

from pathlib import Path

from pdf2md.processors.structure import Section
from pdf2md.writers.obsidian import _inject_wikilinks, write_obsidian
from pdf2md.writers.single_file import write_single_file


def test_write_single_file(tmp_path: Path):
    out = tmp_path / "out.md"
    result = write_single_file("# Hello\n\nWorld", out, "test.pdf")
    assert result.exists()
    content = result.read_text()
    assert 'source: "test.pdf"' in content
    assert "# Hello" in content


def test_write_obsidian_creates_moc(tmp_path: Path):
    sections = [
        Section(title="Intro", level=1, content="Introduction text"),
        Section(title="Chapter One", level=2, content="Body text"),
    ]
    files = write_obsidian(sections, tmp_path / "vault", "book.pdf")

    moc = tmp_path / "vault" / "_MOC.md"
    assert moc.exists()
    moc_text = moc.read_text()
    assert "[[" in moc_text
    assert "Chapter One" in moc_text
    assert len(files) == 3  # MOC + 2 sections


def test_write_obsidian_frontmatter(tmp_path: Path):
    sections = [
        Section(title="Races", level=2, content="Dwarf, Elf, etc."),
    ]
    files = write_obsidian(sections, tmp_path / "vault", "phb.pdf")
    content = files[1].read_text()
    assert 'source: "phb.pdf"' in content
    assert 'section: "Races"' in content


def test_write_obsidian_skips_empty_preamble(tmp_path: Path):
    sections = [
        Section(title="_preamble", level=0, content=""),
        Section(title="Real Section", level=2, content="stuff"),
    ]
    files = write_obsidian(sections, tmp_path / "vault", "test.pdf")
    names = [f.name for f in files]
    assert not any("preamble" in n for n in names)


def test_wikilinks_skip_headings():
    content = "## Races\n\nThe Races of the world are varied."
    result = _inject_wikilinks(content, {"Races"})
    # Heading line must be untouched
    assert result.startswith("## Races\n")
    # Body should get the wikilink
    assert "[[Races|Races]]" in result
