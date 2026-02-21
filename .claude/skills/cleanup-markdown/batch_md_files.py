#!/usr/bin/env python3
"""Batch markdown files from an output directory for parallel agent processing.

Usage: batch_md_files.py <pdf-name-or-output-dir> [--cap BYTES]

Resolves the output directory, collects *.md files (excluding _MOC.md),
and groups them into batches with a soft size cap (default 40KB).

Outputs JSON: {"dir": "<abs-path>", "batches": [["file1.md", ...], ...]}
"""

import argparse
import json
import sys
from pathlib import Path

DEFAULT_CAP = 40 * 1024  # 40 KB


def resolve_output_dir(arg: str) -> Path:
    p = Path(arg)
    if p.is_dir():
        return p.resolve()
    # Look in output/ relative to project root (script is in .claude/skills/cleanup-markdown/)
    project_root = Path(__file__).resolve().parents[3]
    output_root = project_root / "output"
    stem = p.stem if p.suffix == ".pdf" else p.name
    # Try exact match, then case-insensitive
    for d in output_root.iterdir():
        if d.is_dir() and d.name == stem:
            return d.resolve()
    for d in output_root.iterdir():
        if d.is_dir() and d.name.lower() == stem.lower():
            return d.resolve()
    print(f"Error: no output directory found for '{arg}'", file=sys.stderr)
    sys.exit(1)


def collect_files(directory: Path, include_moc: bool = False) -> list[tuple[Path, int]]:
    """Return (path, size) pairs sorted by size descending, excluding _MOC.md unless include_moc."""
    files = []
    for f in sorted(directory.glob("*.md")):
        if f.name == "_MOC.md" and not include_moc:
            continue
        files.append((f, f.stat().st_size))
    files.sort(key=lambda x: x[1], reverse=True)
    return files


def batch_files(files: list[tuple[Path, int]], cap: int) -> list[list[str]]:
    batches: list[list[str]] = []
    current_batch: list[str] = []
    current_size = 0
    for path, size in files:
        if current_batch and current_size + size > cap:
            batches.append(current_batch)
            current_batch = []
            current_size = 0
        current_batch.append(str(path))
        current_size += size
    if current_batch:
        batches.append(current_batch)
    return batches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="PDF name, stem, or output directory path")
    parser.add_argument("--cap", type=int, default=DEFAULT_CAP, help="Soft batch size cap in bytes")
    parser.add_argument("--include-moc", action="store_true", help="Include _MOC.md in batches")
    args = parser.parse_args()

    directory = resolve_output_dir(args.target)
    files = collect_files(directory, include_moc=args.include_moc)
    if not files:
        print(f"Error: no .md files found in {directory}", file=sys.stderr)
        sys.exit(1)
    batches = batch_files(files, args.cap)
    result = {
        "dir": str(directory),
        "total_files": len(files),
        "batches": batches,
    }
    json.dump(result, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
