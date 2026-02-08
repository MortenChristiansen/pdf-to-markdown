"""Abstract extractor interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ExtractionResult:
    markdown: str
    page_mapping: dict[str, list[int]] = field(default_factory=dict)
    """Map from heading/section title to list of source page numbers (1-indexed)."""


class BaseExtractor(ABC):
    @abstractmethod
    def extract(
        self, pdf_path: Path, *, pages: list[int] | None = None, use_llm: bool = False
    ) -> ExtractionResult:
        """Extract markdown from a PDF. pages is 0-indexed if provided."""
        ...
