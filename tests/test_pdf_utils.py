"""Tests for pdf_utils."""

from pdf2md.pdf_utils import parse_page_range


def test_parse_single_page():
    assert parse_page_range("5", 100) == [4]


def test_parse_range():
    assert parse_page_range("1-3", 100) == [0, 1, 2]


def test_parse_mixed():
    assert parse_page_range("1,3,5-7", 100) == [0, 2, 4, 5, 6]


def test_parse_clamps_to_max():
    assert parse_page_range("1-1000", 5) == [0, 1, 2, 3, 4]


def test_parse_ignores_out_of_range():
    assert parse_page_range("0,999", 10) == []
