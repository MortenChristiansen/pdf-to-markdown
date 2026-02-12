"""Typer CLI for pdf2md."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Optional

import typer

from .config import Config, Engine

app = typer.Typer(name="pdf2md", help="Convert PDF to Obsidian Markdown.")


@app.command()
def convert(
    input_pdf: Annotated[Path, typer.Argument(help="Path to input PDF")],
    output: Annotated[Optional[Path], typer.Option("-o", "--output", help="Output directory")] = None,
    engine: Annotated[Engine, typer.Option(help="Extraction engine")] = Engine.marker,
    use_llm: Annotated[Optional[bool], typer.Option("--use-llm/--no-llm", help="LLM enhancement")] = None,
    split: Annotated[Optional[bool], typer.Option("--split/--no-split", help="Split into per-section files")] = None,
    split_level: Annotated[Optional[int], typer.Option(help="Heading level to split at")] = None,
    pages: Annotated[Optional[str], typer.Option(help="Page range: '1-50' or '1,5,10-20'")] = None,
    config_file: Annotated[Optional[Path], typer.Option("-c", "--config", help="YAML config file")] = None,
    game_system: Annotated[Optional[str], typer.Option(help="TTRPG system hint")] = None,
    batch_size: Annotated[Optional[int], typer.Option(help="Pages per batch (0=all at once, reduces memory)")] = None,
):
    """Convert a PDF to Obsidian-ready Markdown."""
    if not input_pdf.exists():
        typer.echo(f"Error: {input_pdf} not found", err=True)
        raise typer.Exit(1)

    cfg = Config.from_yaml(config_file) if config_file else Config()
    cfg = cfg.merge_cli(
        engine=engine if engine != Engine.marker else None,
        use_llm=use_llm,
        split=split,
        split_level=split_level,
        pages=pages,
        output=output,
        game_system=game_system,
        batch_size=batch_size,
    )

    from .pipeline import run_convert

    typer.echo(f"Converting {input_pdf.name} (engine={cfg.engine.value})...")
    files = run_convert(input_pdf, cfg)
    typer.echo(f"Done. Wrote {len(files)} files to {files[0].parent}")


@app.command()
def info(
    input_pdf: Annotated[Path, typer.Argument(help="Path to input PDF")],
):
    """Show PDF metadata, page count, and detected TOC."""
    if not input_pdf.exists():
        typer.echo(f"Error: {input_pdf} not found", err=True)
        raise typer.Exit(1)

    from .pipeline import run_info

    pdf_info = run_info(input_pdf)
    typer.echo(f"File:   {pdf_info.path.name}")
    typer.echo(f"Title:  {pdf_info.title}")
    typer.echo(f"Author: {pdf_info.author or '(none)'}")
    typer.echo(f"Pages:  {pdf_info.page_count}")

    if pdf_info.toc:
        typer.echo(f"\nTOC ({len(pdf_info.toc)} entries):")
        for entry in pdf_info.toc:
            indent = "  " * (entry.level - 1)
            typer.echo(f"  {indent}{entry.title} (p.{entry.page})")
    else:
        typer.echo("\nNo embedded TOC found.")


if __name__ == "__main__":
    app()
