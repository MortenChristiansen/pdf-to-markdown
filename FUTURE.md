# Future Work

## Phase 2: Claude Vision Extractor
- Implement `claude_extractor.py` using Anthropic SDK or Claude Code CLI
- Per-page image rendering via PyMuPDF for Claude input
- Prompt templates in `prompts.py` for TTRPG-optimized extraction

## Phase 2: TTRPG Processors
- Stat block detection (AC/HP/Speed pattern → `> [!monster]` callout)
- Spell block formatting
- Sidebar detection → `> [!rule]` or `> [!note]` callouts
- Game-system-specific processors (dnd5e, pf2e)
- Auto-detect game system from content

## Hybrid Mode
- Use Marker for bulk extraction, Claude for "hard" pages
- Confidence scoring to auto-select engine per page
- Diff/merge Marker + Claude outputs

## Quality & Polish
- Page-number tracking through pipeline (map sections → source pages)
- Image extraction and embedding
- Table quality validation
- Output quality scoring

## Batch & Scale
- Multi-PDF batch processing
- Resume/checkpoint for large books
- Parallel page processing
- Progress bars with rich
