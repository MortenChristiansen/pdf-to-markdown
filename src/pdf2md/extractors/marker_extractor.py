"""Marker-based PDF extraction."""

from __future__ import annotations

from pathlib import Path

from marker.config.parser import ConfigParser
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict
from marker.output import text_from_rendered

from .base import BaseExtractor, ExtractionResult


class MarkerExtractor(BaseExtractor):
    def __init__(self) -> None:
        self._models: dict | None = None

    def _ensure_models(self) -> dict:
        if self._models is None:
            self._models = create_model_dict()
        return self._models

    def extract(
        self, pdf_path: Path, *, pages: list[int] | None = None, use_llm: bool = False
    ) -> ExtractionResult:
        config: dict = {"output_format": "markdown"}
        if pages is not None:
            # Marker page_range uses comma-separated 0-indexed pages
            config["page_range"] = ",".join(str(p) for p in pages)
        if use_llm:
            config["use_llm"] = True

        config_parser = ConfigParser(config)
        converter = PdfConverter(
            config=config_parser.generate_config_dict(),
            artifact_dict=self._ensure_models(),
            processor_list=config_parser.get_processors(),
            renderer=config_parser.get_renderer(),
        )

        rendered = converter(str(pdf_path))
        text, metadata, images = text_from_rendered(rendered)

        return ExtractionResult(markdown=text)
