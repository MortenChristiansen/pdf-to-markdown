---
name: fix-links
description: "Fix broken wikilinks in markdown output so all links resolve to real files. Invoke with /fix-links <pdf-name-or-output-dir>. Argument can be a PDF filename, stem, or output directory path."
user_invocable: true
argument: "<pdf-name-or-output-dir>"
---

# Fix Links

Fix broken wikilinks in markdown files so every `[[link]]` resolves to an actual `.md` file in the output directory. Uses a Python script to scan all files, cross-reference targets against real filenames, and produce a batched fix plan.

**Safe for parallel use** — each agent only modifies the link markup within its assigned files. No files are renamed or moved.

### Step 1: Run the analysis script

Run via Bash:
```
.venv/bin/python .claude/skills/fix-links/find_broken_links.py "<argument>"
```

This scans all `.md` files, extracts wikilinks, cross-references targets against actual filenames, and outputs JSON:
```json
{
  "dir": "/abs/path",
  "total_files": 825,
  "total_links": 5868,
  "broken_count": 50,
  "unresolvable": 1,
  "files_to_fix": 30,
  "batches": [
    [
      {
        "file": "/abs/path/file.md",
        "fixes": [
          {"line": 6, "old": "[[Bad|Text]]", "new": "[[Good|Text]]", "reason": "slug_match"},
          {"line": 12, "old": "[[Ambig|X]]", "new": null, "reason": "ambiguous:100-Foo,200-Foo"}
        ]
      }
    ]
  ]
}
```

If the script exits non-zero, report its stderr and stop.

### Step 2: Report summary and check for work

Print a summary: total links scanned, broken count, unresolvable count, files needing fixes, number of batches.

If `broken_count` is 0, report "All links resolve correctly" and stop.

### Step 3: Spawn sub-agents

For each batch, launch a **Task** sub-agent with:
- `subagent_type`: `"general-purpose"`
- `model`: `"haiku"`
- A prompt containing:
  - The **Link Fix Rules for Sub-Agents** section below (copy verbatim)
  - The batch data (the array of `{file, fixes}` objects for that batch)

Launch **all** batches in a single message so they run in parallel. Do NOT wait for one batch before launching the next.

Tell each agent: "Do NOT send a summary back. Just fix the files silently. Reply with only the word DONE when finished."

### Step 4: Report

After all agents finish, report:
- Total files processed
- Number of batches / agents used
- How many fixes were applied vs skipped (ambiguous/no_match)
- That link fixing is complete

Do NOT re-read or verify the files yourself — trust the agents.

---

## Link Fix Rules for Sub-Agents

You are a link-fixing agent. You receive a list of files, each with specific broken wikilinks and their fixes. Apply the fixes using the Edit tool.

### How to apply fixes

For each file in your batch:

1. **Read the file** using the Read tool.

2. **Apply each fix** where `"new"` is not null:
   - Use the Edit tool with `old_string` set to the `"old"` value and `new_string` set to the `"new"` value.
   - If the `old_string` is not unique in the file, include surrounding text from the line to make it unique.

3. **Handle ambiguous fixes** (`"new": null`, reason starts with `"ambiguous:"`):
   - The reason field lists candidate targets, e.g. `"ambiguous:100-Foo,200-Foo"`.
   - Read the surrounding context in the file to determine which target makes sense.
   - If the link appears in a section that discusses a topic matching one candidate, use that one.
   - If you cannot determine the correct target with confidence, **skip it** — do not guess.
   - When fixing an ambiguous link, construct the new link as `[[chosen-target|original display text]]`, cleaning the display text of any `**`, `*`, or HTML tags.

4. **Handle no_match fixes** (`"new": null`, reason is `"no_match"`):
   - Skip these. Do not attempt to fix links with no suggested target.

### Fix reasons reference

| Reason | Meaning | Action |
|--------|---------|--------|
| `slug_match` | Target matches a file after adding numeric prefix | Apply `new` directly |
| `slug_case_match` | Same but with case correction | Apply `new` directly |
| `markup_in_target` | Target had embedded `[[]]`, `**`, `*`, or HTML | Apply `new` directly |
| `display_cleanup` | Target OK but display text has formatting artifacts | Apply `new` directly |
| `ambiguous:X,Y` | Target matches multiple files | Use context to pick; skip if unsure |
| `no_match` | No matching file found | Skip |

### Do NOT
- Change any text outside of wikilinks
- Rename or move any files
- Add new links that weren't in the fix list
- Modify YAML frontmatter
- Change the target portion of a fix beyond what the script suggested
