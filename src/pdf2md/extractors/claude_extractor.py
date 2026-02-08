"""Claude Vision extractor — Phase 2 stub."""

from __future__ import annotations

from pathlib import Path

from .base import BaseExtractor, ExtractionResult


class ClaudeExtractor(BaseExtractor):
    def extract(
        self, pdf_path: Path, *, pages: list[int] | None = None, use_llm: bool = False
    ) -> ExtractionResult:
        raise NotImplementedError("Claude Vision extractor not yet implemented (Phase 2)")
