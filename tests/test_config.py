from __future__ import annotations

from pathlib import Path

import pytest

from dancefilter.config import AppConfig, ConfigError, load_config


def _write(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "config.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_none_returns_defaults() -> None:
    assert load_config(None) == AppConfig()


def test_empty_file_returns_defaults(tmp_path: Path) -> None:
    assert load_config(_write(tmp_path, "")) == AppConfig()


def test_overrides_are_applied_and_typed(tmp_path: Path) -> None:
    cfg = load_config(
        _write(
            tmp_path,
            "paths:\n  previews_dir: /tmp/previews\n"
            "gpu:\n  vram_headroom_mb: 1536\n  allow_cpu_fallback: false\n"
            "segmentation:\n  song_gap_seconds: 30\n",
        )
    )
    assert cfg.paths.previews_dir == Path("/tmp/previews")
    assert cfg.gpu.vram_headroom_mb == 1536
    assert cfg.gpu.allow_cpu_fallback is False
    assert cfg.segmentation.song_gap_seconds == 30.0


@pytest.mark.parametrize(
    ("text", "match"),
    [
        ("gpuu:\n  vram_headroom_mb: 1\n", "unknown top-level"),
        ("gpu:\n  vram_headroom: 1\n", "unknown keys in 'gpu'"),
        ("gpu:\n  allow_cpu_fallback: 'false'\n", "expected bool"),
        ("gpu:\n  vram_headroom_mb: 1.5\n", "expected int"),
        ("gpu:\n  vram_headroom_mb: -1\n", ">= 0"),
        ("segmentation:\n  song_gap_seconds: 0\n", "> 0"),
        ("gpu: 5\n", "must be a mapping"),
        ("- a\n- b\n", "top-level config must be a mapping"),
        ("gpu: [unclosed\n", "invalid YAML"),
    ],
)
def test_invalid_configs_fail_loudly(tmp_path: Path, text: str, match: str) -> None:
    with pytest.raises(ConfigError, match=match):
        load_config(_write(tmp_path, text))


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "nope.yaml")
