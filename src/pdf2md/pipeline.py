"""Pipeline orchestration: Introspect → Extract → Process → Write."""

from __future__ import annotations

from pathlib import Path

from .config import Config, Engine
from .extractors.base import ExtractionResult
from .extractors.marker_extractor import MarkerExtractor
from .pdf_utils import PdfInfo, get_pdf_info, parse_page_range
from .processors.cleanup import clean
from .processors.structure import normalize_headings, split_sections
from .processors.ttrpg import format_ttrpg
from .writers.obsidian import write_obsidian
from .writers.single_file import write_single_file


def _get_extractor(engine: Engine):
    if engine in (Engine.marker, Engine.auto):
        return MarkerExtractor()
    if engine == Engine.claude:
        from .extractors.claude_extractor import ClaudeExtractor
        return ClaudeExtractor()
    raise ValueError(f"Unknown engine: {engine}")


def run_info(pdf_path: Path) -> PdfInfo:
    """Introspect a PDF and return info."""
    return get_pdf_info(pdf_path)


def run_convert(pdf_path: Path, config: Config) -> list[Path]:
    """Full conversion pipeline. Returns list of output files."""
    # 1. Introspect
    info = run_info(pdf_path)

    # 2. Parse page range
    pages = None
    if config.pages:
        pages = parse_page_range(config.pages, info.page_count)

    # 3. Extract
    extractor = _get_extractor(config.engine)
    result: ExtractionResult = extractor.extract(
        pdf_path, pages=pages, use_llm=config.use_llm
    )

    # 4. Process
    md = result.markdown
    md = clean(md, config.header_patterns or None)
    md = normalize_headings(md)
    md = format_ttrpg(md, config.game_system)

    # 5. Write
    output_dir = config.output or Path("output") / pdf_path.stem
    source_name = pdf_path.name

    if config.split:
        sections = split_sections(md, config.split_level)
        return write_obsidian(sections, output_dir, source_name)
    else:
        out_file = output_dir / f"{pdf_path.stem}.md"
        return [write_single_file(md, out_file, source_name)]
