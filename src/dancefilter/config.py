"""Typed application configuration loaded from YAML.

Unknown keys are rejected so that typos in a config file fail loudly instead of
silently falling back to defaults.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    """Raised when a configuration file is missing, malformed, or invalid."""


@dataclass(frozen=True)
class PathsConfig:
    previews_dir: Path = Path("data/previews")
    outputs_dir: Path = Path("outputs")


@dataclass(frozen=True)
class GpuConfig:
    # VRAM kept free for the OS/display; the rest is the usable budget.
    vram_headroom_mb: int = 1024
    allow_cpu_fallback: bool = True


@dataclass(frozen=True)
class SegmentationConfig:
    # Minimum pause between consecutive shots that suggests a new song.
    song_gap_seconds: float = 20.0


@dataclass(frozen=True)
class AppConfig:
    paths: PathsConfig = field(default_factory=PathsConfig)
    gpu: GpuConfig = field(default_factory=GpuConfig)
    segmentation: SegmentationConfig = field(default_factory=SegmentationConfig)

    def __post_init__(self) -> None:
        if self.gpu.vram_headroom_mb < 0:
            raise ConfigError("gpu.vram_headroom_mb must be >= 0")
        if self.segmentation.song_gap_seconds <= 0:
            raise ConfigError("segmentation.song_gap_seconds must be > 0")


def _coerce(default: Any, value: Any, where: str) -> Any:
    """Strictly convert a YAML scalar to the type of ``default`` (no silent casts)."""
    if isinstance(default, bool):
        ok = isinstance(value, bool)
    elif isinstance(default, int):
        ok = isinstance(value, int) and not isinstance(value, bool)
    elif isinstance(default, float):
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif isinstance(default, Path):
        ok = isinstance(value, str) and value != ""
    else:  # pragma: no cover - only reachable if a new field type is added
        ok = False
    if not ok:
        expected = type(default).__name__
        raise ConfigError(f"invalid value for '{where}': {value!r} (expected {expected})")
    return type(default)(value)


def _build_section(cls: type[Any], section: str, raw: Any) -> Any:
    if raw is None:
        return cls()
    if not isinstance(raw, dict):
        raise ConfigError(f"'{section}' must be a mapping")
    allowed = {f.name: f for f in fields(cls)}
    unknown = set(raw) - set(allowed)
    if unknown:
        raise ConfigError(f"unknown keys in '{section}': {sorted(unknown)}")
    defaults = cls()
    kwargs = {
        key: _coerce(getattr(defaults, key), value, f"{section}.{key}")
        for key, value in raw.items()
    }
    return cls(**kwargs)


def load_config(path: Path | None) -> AppConfig:
    """Load configuration from ``path``; ``None`` returns the defaults."""
    if path is None:
        return AppConfig()
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except FileNotFoundError as exc:
        raise ConfigError(f"config file not found: {path}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise ConfigError("top-level config must be a mapping")

    sections = {"paths": PathsConfig, "gpu": GpuConfig, "segmentation": SegmentationConfig}
    unknown = set(raw) - set(sections)
    if unknown:
        raise ConfigError(f"unknown top-level keys: {sorted(unknown)}")
    built = {name: _build_section(cls, name, raw.get(name)) for name, cls in sections.items()}
    return AppConfig(**built)
