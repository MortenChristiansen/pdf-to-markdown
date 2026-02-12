"""Configuration via Pydantic models + YAML loading."""

from __future__ import annotations

from enum import Enum
from pathlib import Path

import yaml
from pydantic import BaseModel


class Engine(str, Enum):
    marker = "marker"
    claude = "claude"
    auto = "auto"


class Config(BaseModel):
    engine: Engine = Engine.marker
    use_llm: bool = False
    split: bool = True
    split_level: int = 2
    pages: str | None = None
    output: Path | None = None
    batch_size: int = 0  # pages per batch; 0 = all at once
    game_system: str = "generic"
    header_patterns: list[str] = []

    @classmethod
    def from_yaml(cls, path: Path) -> Config:
        with open(path) as f:
            data = yaml.safe_load(f) or {}
        return cls(**data)

    def merge_cli(self, **overrides) -> Config:
        """Return new Config with non-None CLI overrides applied."""
        data = self.model_dump()
        for k, v in overrides.items():
            if v is not None:
                data[k] = v
        return Config(**data)
