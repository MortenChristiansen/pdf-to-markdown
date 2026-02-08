"""Tests for config."""

from pathlib import Path

from pdf2md.config import Config, Engine


def test_default_config():
    c = Config()
    assert c.engine == Engine.marker
    assert c.split is True
    assert c.split_level == 2


def test_from_yaml(tmp_path: Path):
    yaml_file = tmp_path / "config.yaml"
    yaml_file.write_text("engine: marker\nsplit_level: 3\nuse_llm: true\n")
    c = Config.from_yaml(yaml_file)
    assert c.split_level == 3
    assert c.use_llm is True


def test_merge_cli():
    c = Config()
    c2 = c.merge_cli(split_level=4, pages="1-10")
    assert c2.split_level == 4
    assert c2.pages == "1-10"
    assert c.split_level == 2  # original unchanged
