#!/usr/bin/env python3
"""Scan markdown files for broken wikilinks and suggest fixes.

Usage: find_broken_links.py <output-dir-or-pdf-name> [--batch-size N]

Extracts all [[target]] and [[target|display]] wikilinks, cross-references
targets against actual .md files in the directory, and outputs a JSON report
with batched fix instructions for broken links.

Output JSON:
{
  "dir": "/abs/path",
  "total_files": 825,
  "total_links": 5000,
  "broken_count": 25,
  "unresolvable": 3,
  "files_to_fix": 12,
  "batches": [
    [
      {
        "file": "/abs/path/file.md",
        "fixes": [
          {"line": 6, "old": "[[Bad|Text]]", "new": "[[Good|Text]]", "reason": "..."}
        ]
      }
    ]
  ]
}
"""

import argparse
import json
import re
import sys
from difflib import get_close_matches
from pathlib import Path

DEFAULT_BATCH_SIZE = 20


def resolve_output_dir(arg: str) -> Path:
    """Resolve argument to an output directory path."""
    p = Path(arg)
    if p.is_dir():
        return p.resolve()
    project_root = Path(__file__).resolve().parents[3]
    output_root = project_root / "output"
    stem = p.stem if p.suffix == ".pdf" else p.name
    for d in output_root.iterdir():
        if d.is_dir() and d.name == stem:
            return d.resolve()
    for d in output_root.iterdir():
        if d.is_dir() and d.name.lower() == stem.lower():
            return d.resolve()
    print(f"Error: no output directory found for '{arg}'", file=sys.stderr)
    sys.exit(1)


def extract_wikilinks(text: str) -> list[tuple[int, str]]:
    """Extract wikilinks from text, handling nesting.

    Returns [(line_number, full_match)] where full_match includes [[ and ]].
    """
    results = []
    lines = text.split("\n")
    for line_idx, line in enumerate(lines):
        i = 0
        while i < len(line) - 1:
            if line[i : i + 2] == "[[":
                start = i
                depth = 0
                j = i
                while j < len(line) - 1:
                    if line[j : j + 2] == "[[":
                        depth += 1
                        j += 2
                    elif line[j : j + 2] == "]]":
                        depth -= 1
                        if depth == 0:
                            results.append((line_idx + 1, line[start : j + 2]))
                            i = j + 2
                            break
                        j += 2
                    else:
                        j += 1
                else:
                    # No matching ]], skip
                    i += 2
                    continue
                continue
            i += 1
    return results


def parse_wikilink(full: str) -> tuple[str, str | None]:
    """Parse [[target|display]] → (target, display). Display is None if absent.

    Handles \\| (escaped pipe in tables) as a normal separator.
    """
    inner = full[2:-2]
    depth = 0
    for i in range(len(inner)):
        if inner[i : i + 2] == "[[":
            depth += 1
        elif inner[i : i + 2] == "]]":
            depth -= 1
        elif inner[i] == "|" and depth == 0:
            # Strip trailing backslash from target (table-escaped pipe)
            target = inner[:i].rstrip("\\")
            return target, inner[i + 1 :]
    return inner, None


def clean_target(target: str) -> str:
    """Strip embedded markup from a wikilink target to recover the file slug."""
    # Flatten nested wikilinks: [[Foo|Bar]] → Foo (keep target side only)
    cleaned = re.sub(r"\[\[([^\]|]*?)(?:\|[^\]]*?)?\]\]", r"\1", target)
    # Strip formatting markers and stray backslashes
    cleaned = cleaned.replace("\\*", "")
    cleaned = cleaned.replace("\\", "")
    cleaned = cleaned.replace("**", "")
    cleaned = cleaned.replace("*", "")
    # Strip HTML tags
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    return cleaned.strip()


def clean_display(display: str) -> str:
    """Strip formatting markers and HTML tags from display text."""
    # Unescape \* to placeholder, strip ** and *, restore placeholder as *
    cleaned = display.replace("\\*", "\x00")
    cleaned = cleaned.replace("**", "")
    cleaned = cleaned.replace("*", "")
    cleaned = cleaned.replace("\x00", "*")
    # Strip HTML tags
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    return cleaned.strip()


def build_fixed_link(target: str, display: str | None, new_target: str) -> str:
    """Build corrected wikilink, also cleaning display text."""
    if display is not None:
        new_display = clean_display(display)
        return f"[[{new_target}|{new_display}]]"
    return f"[[{new_target}]]"


def build_slug_map(valid_targets: set[str]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Build maps from slug (without numeric prefix) to full stem(s).

    Returns (unique_slugs, ambiguous_slugs) where:
    - unique_slugs: {slug: full_stem} for unambiguous matches
    - ambiguous_slugs: {slug: [stem1, stem2, ...]} for duplicates
    """
    slug_to_stems: dict[str, list[str]] = {}
    for stem in valid_targets:
        m = re.match(r"^\d+-(.+)$", stem)
        if m:
            slug = m.group(1)
            slug_to_stems.setdefault(slug, []).append(stem)

    unique = {}
    ambiguous = {}
    for slug, stems in slug_to_stems.items():
        if len(stems) == 1:
            unique[slug] = stems[0]
        else:
            ambiguous[slug] = sorted(stems)

    return unique, ambiguous


def resolve_target(
    target: str,
    valid_targets: set[str],
    valid_lower: dict[str, str],
    unique_slugs: dict[str, str],
    ambiguous_slugs: dict[str, list[str]],
    valid_list: list[str],
) -> tuple[str | None, str]:
    """Try to resolve a target to a valid file stem.

    Returns (resolved_stem_or_None, reason).
    """
    # 1. Exact match on full stem
    if target in valid_targets:
        return target, "exact"

    # 2. Clean markup and try exact match
    cleaned = clean_target(target)
    if cleaned != target and cleaned in valid_targets:
        return cleaned, "markup_in_target"

    # 3. Slug match (strip numeric prefix from filenames)
    if cleaned in unique_slugs:
        return unique_slugs[cleaned], "slug_match"

    # 4. Case-insensitive on full stems
    if cleaned.lower() in valid_lower:
        return valid_lower[cleaned.lower()], "case_mismatch"

    # 5. Case-insensitive slug match
    slug_lower = {k.lower(): v for k, v in unique_slugs.items()}
    if cleaned.lower() in slug_lower:
        return slug_lower[cleaned.lower()], "slug_case_match"

    # 6. Ambiguous slug match — report candidates
    if cleaned in ambiguous_slugs:
        return None, "ambiguous:" + ",".join(ambiguous_slugs[cleaned])
    slug_lower_amb = {k.lower(): v for k, v in ambiguous_slugs.items()}
    if cleaned.lower() in slug_lower_amb:
        return None, "ambiguous:" + ",".join(slug_lower_amb[cleaned.lower()])

    # 7. Fuzzy match on slugs (more useful than matching full prefixed names)
    slug_list = sorted(unique_slugs.keys())
    close = get_close_matches(cleaned, slug_list, n=1, cutoff=0.9)
    if close:
        return unique_slugs[close[0]], "fuzzy_slug"

    # 8. Fuzzy match on full stems
    close = get_close_matches(cleaned, valid_list, n=1, cutoff=0.9)
    if close:
        return close[0], "fuzzy_full"

    return None, "no_match"


def analyze_directory(directory: Path) -> dict:
    """Scan all .md files for broken wikilinks and compute fixes."""
    all_files = sorted(directory.glob("*.md"))
    valid_targets = {f.stem for f in all_files}
    valid_list = sorted(valid_targets)
    valid_lower = {t.lower(): t for t in valid_targets}
    unique_slugs, ambiguous_slugs = build_slug_map(valid_targets)

    total_links = 0
    broken_count = 0
    unresolvable = 0
    files_to_fix = []

    for f in all_files:
        text = f.read_text(encoding="utf-8")
        wikilinks = extract_wikilinks(text)
        fixes = []

        for line_num, full in wikilinks:
            total_links += 1
            target, display = parse_wikilink(full)

            resolved, reason = resolve_target(
                target, valid_targets, valid_lower,
                unique_slugs, ambiguous_slugs, valid_list,
            )

            if reason == "exact":
                # Target resolves — only check display text cleanup
                if display is not None:
                    new_display = clean_display(display)
                    if new_display != display:
                        new_link = f"[[{target}|{new_display}]]"
                        fixes.append(
                            {
                                "line": line_num,
                                "old": full,
                                "new": new_link,
                                "reason": "display_cleanup",
                            }
                        )
                        broken_count += 1
                continue

            if resolved is not None:
                new_link = build_fixed_link(target, display, resolved)
                fixes.append(
                    {
                        "line": line_num,
                        "old": full,
                        "new": new_link,
                        "reason": reason,
                    }
                )
                broken_count += 1
            else:
                fixes.append(
                    {
                        "line": line_num,
                        "old": full,
                        "new": None,
                        "reason": reason,
                    }
                )
                broken_count += 1
                unresolvable += 1

        if fixes:
            files_to_fix.append({"file": str(f), "fixes": fixes})

    return {
        "dir": str(directory),
        "total_files": len(all_files),
        "total_links": total_links,
        "broken_count": broken_count,
        "unresolvable": unresolvable,
        "files_to_fix": len(files_to_fix),
        "file_data": files_to_fix,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", help="PDF name, stem, or output directory path")
    parser.add_argument(
        "--batch-size",
        type=int,
        default=DEFAULT_BATCH_SIZE,
        help="Max files per agent batch (default 20)",
    )
    args = parser.parse_args()

    directory = resolve_output_dir(args.target)
    analysis = analyze_directory(directory)

    # Batch the file_data
    file_data = analysis.pop("file_data")
    batches = []
    for i in range(0, len(file_data), args.batch_size):
        batches.append(file_data[i : i + args.batch_size])
    analysis["batches"] = batches

    json.dump(analysis, sys.stdout, indent=2)


if __name__ == "__main__":
    main()
