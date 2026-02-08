"""TTRPG-specific formatting — Phase 2 stub.

Future: detect stat blocks, spell descriptions, sidebars and convert
them to Obsidian callout syntax (> [!monster], > [!rule], etc.).
"""

from __future__ import annotations


def format_ttrpg(markdown: str, game_system: str = "generic") -> str:
    """Apply TTRPG-specific formatting. Currently a pass-through."""
    return markdown
