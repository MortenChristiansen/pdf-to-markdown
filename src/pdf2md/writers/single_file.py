"""Single-file markdown writer."""

from __future__ import annotations

from pathlib import Path


def write_single_file(markdown: str, output_path: Path, source_name: str) -> Path:
    """Write markdown to a single file with basic frontmatter."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fm = f"---\nsource: \"{source_name}\"\n---\n\n"
    output_path.write_text(fm + markdown + "\n")
    return output_path
