# Skill: cleanup-md

## Description
Clean up OCR/parsing artifacts in markdown files generated from PDF conversion.

## Usage
```
/cleanup-md <pdf-name-or-output-dir>
```
The argument can be a PDF filename (e.g. `[AM5e]Covenants.pdf`), a stem (e.g. `[AM5e]Covenants`), or a path to an output directory.

## Instructions

You are cleaning up markdown files produced by a PDF-to-markdown conversion pipeline. The files contain OCR and layout-parsing artifacts that need fixing.

### Step 1: Resolve the output directory

Find the output directory:
- If the argument is a directory path that exists, use it directly
- Otherwise look in `output/` for a folder matching the argument (strip `.pdf` if present)
- If no match, report the error and stop

### Step 2: List and batch the files

1. Glob for `*.md` files in the output directory
2. **Exclude** `_MOC.md` — it is an index file and must not be modified
3. Read each file to get its byte size (use `wc -c` via Bash on all files at once)
4. Sort files by size descending
5. Create batches with a **soft cap of 40 KB total content per batch** (i.e. keep adding files until the next file would push the batch over 40 KB, then start a new batch). A single file that exceeds 40 KB gets its own batch.

This keeps each sub-agent's context small even for the worst-case 800-file scenario.

### Step 3: Spawn sub-agents

For each batch, launch a **Task** sub-agent with:
- `subagent_type`: `"general-purpose"`
- `model`: `"haiku"`
- A prompt containing:
  - The full cleanup rules (copy the **Cleanup Rules for Sub-Agents** section below verbatim into each prompt)
  - The list of absolute file paths in that batch

Launch **all** batches in a single message so they run in parallel. Do NOT wait for one batch before launching the next.

Tell each agent: "Do NOT send a summary back. Just fix the files silently. Reply with only the word DONE when finished."

### Step 4: Report

After all agents finish, report:
- Total files processed
- Number of batches / agents used
- That cleanup is complete

Do NOT re-read or verify the files yourself — trust the agents.

---

## Cleanup Rules for Sub-Agents

You are a markdown cleanup agent. For each file listed below, read it, apply the fixes described, and write it back using the Edit tool (or Write if extensive changes are needed). Work through files one at a time.

**CRITICAL: Preserve all of the following exactly as-is:**
- YAML frontmatter blocks (`---` delimited)
- Wikilinks: `[[target]]` or `[[target|display text]]`
- Markdown links: `[text](url)`
- Heading markers (`#`, `##`, etc.) and their hierarchy
- Bold/italic markers where they are clearly intentional formatting

### Fixes to apply

#### 1. Rejoin paragraphs split by page breaks
A paragraph that ends mid-sentence (no terminal punctuation: `.`, `!`, `?`, `:`) followed by one or more blank lines and then a continuation that starts with a lowercase letter or appears to continue the sentence — join them into one paragraph.

Example before:
```
center of its


magical space. The stone is not native
```
Example after:
```
center of its magical space. The stone is not native
```

**But do NOT join** across heading boundaries. If a `#`/`##`/etc. line appears between the fragments, leave them separate.

#### 2. Rejoin hyphenated line breaks
If a line ends with a hyphen followed by a newline (and the next line starts lowercase), remove the hyphen and join. This fixes words like `defen-\nsible` → `defensible`.

If the hyphenated word is a real compound word (e.g. `self-aware`, `vis-producing`, `day-to-day`), leave it. A good heuristic: if the part after the hyphen starts with a capital letter or the result wouldn't be a single English word, leave it.

#### 3. Fix missing first characters from page breaks
Sometimes the start of a page loses its first few characters. Look for lines that begin with a lowercase fragment that completes a word from a nearby truncated line. For example:

```
in similarly defen-

### Things to Avoid
...
sible positions should take this Boon
```

Here `sible positions should take this Boon` is an orphaned continuation. If you can find where it belongs (the truncated `defen-` earlier), rejoin it there: `in similarly defensible positions should take this Boon`. Then remove the orphaned line.

If you cannot confidently determine where an orphan belongs, **leave it alone**.

#### 4. Fix missing drop-cap first letter
PDFs often use a decorative image (drop cap) for the first letter of a chapter or section. OCR cannot read these, so the first word of a paragraph may be missing its initial letter (e.g. `he covenant` instead of `The covenant`, `agic` instead of `Magic`).

Signs of a missing drop cap:
- The first word of a section/page is not a real English word, but adding a single capital letter to the front produces one (e.g. `ovenants` → `Covenants`, `agic` → `Magic`, `he` → `The` or `She`)
- It appears right after a heading or at the very start of the file's body content (after frontmatter)
- The "word" starts lowercase where you'd expect a capital letter to begin a new section

When you detect this, prepend the most likely missing capital letter. Only do this when you are confident — if multiple letters could fit, pick the one that makes the most sense in context. If unsure, leave it alone.

#### 5. Remove spurious blank lines inside paragraphs
If a paragraph has a single blank line in the middle but the text clearly continues (no heading, no list, no blockquote boundary), remove the extra blank line.

Only do this when the surrounding text is clearly one continuous paragraph. Do NOT collapse intentional spacing between sections.

#### 6. Fix common OCR errors
Apply these substitutions only when they clearly fix an error in context:
- `rn` → `m` when it produces a real word (e.g. `firrn` → `firm`, `harn` → `harm`) — but be conservative; many words legitimately contain `rn`
- `l` (lowercase L) ↔ `I` (uppercase i) when clearly wrong in context (e.g. `ln` at start of sentence → `In`)
- `0` ↔ `O` when clearly wrong in context (e.g. `0rder` → `Order`)
- `vv` → `w` when it produces a real word
- Stray ligature artifacts or unicode replacement characters — remove or fix if obvious

**Be very conservative with OCR fixes.** Only fix when you are highly confident. A false positive is worse than a missed fix.

#### 7. Fix broken table formatting
If a table's column data has been collapsed onto a single line (all cells concatenated with spaces), and you can see column headers nearby, leave it — table reconstruction is too error-prone.

But if a table has obvious minor damage (e.g. a missing `|` at the start/end of a row, or a header separator line like `|---|---|` that's slightly off), fix those.

#### 8. Do NOT do any of the following
- Do not change the meaning or wording of the text
- Do not add new content or commentary
- Do not reformat headings or change heading levels
- Do not modify wikilinks or markdown links in any way
- Do not remove italic/bold formatting that was in the original
- Do not "improve" the writing style
- Do not touch the YAML frontmatter
- Do not change list formatting unless clearly broken
- Do not merge separate sections that happen to be short
