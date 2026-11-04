"""YAML config loading with explicit, early errors."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    """Raised for a missing or malformed configuration file/key."""


def load_config(path: Path | str, required: list[str] | None = None) -> dict[str, Any]:
    """Load a YAML mapping and verify that dotted `required` keys are present."""
    p = Path(path)
    if not p.is_file():
        raise ConfigError(f"Config file not found: {p}")
    with open(p) as f:
        cfg = yaml.safe_load(f)
    if not isinstance(cfg, dict):
        raise ConfigError(f"Config {p} must be a YAML mapping, got {type(cfg).__name__}")
    for key in required or []:
        get_key(cfg, key, source=str(p))
    return cfg


def get_key(cfg: dict[str, Any], dotted: str, source: str = "config") -> Any:
    cur: Any = cfg
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise ConfigError(f"Missing required key '{dotted}' in {source}")
        cur = cur[part]
    return cur
