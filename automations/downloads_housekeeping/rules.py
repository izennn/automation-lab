from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
from typing import Any


@dataclass(frozen=True)
class Config:
    source_dir: Path
    min_age_hours: int
    destination_root: Path
    destinations: dict[str, Path]
    rules: dict[str, tuple[str, ...]]
    collision_strategy: str
    log_file: Path
    state_file: Path


def _expand_path(value: str) -> Path:
    return Path(os.path.expanduser(value)).resolve()


def _parse_value(raw_value: str) -> Any:
    value = raw_value.strip()
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    if value.startswith("[") and value.endswith("]"):
        inner = value[1:-1].strip()
        if not inner:
            return []
        parts = [part.strip() for part in inner.split(",")]
        return [_parse_value(part) for part in parts]
    if value.isdigit():
        return int(value)
    raise ValueError(f"Unsupported TOML value: {raw_value}")


def _load_simple_toml(config_path: Path) -> dict[str, Any]:
    data: dict[str, Any] = {}
    current_section: dict[str, Any] | None = None

    for raw_line in config_path.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section_name = line[1:-1]
            current_section = data.setdefault(section_name, {})
            continue
        if "=" not in line or current_section is None:
            raise ValueError(f"Unsupported TOML line: {raw_line}")

        key, raw_value = line.split("=", 1)
        current_section[key.strip()] = _parse_value(raw_value)

    return data


def load_config(config_path: Path) -> Config:
    raw = _load_simple_toml(config_path)

    source_dir = _expand_path(raw["source"]["directory"])
    min_age_hours = int(raw["source"].get("min_age_hours", 24))
    destination_root = _expand_path(raw["destination"]["root"])

    destinations: dict[str, Path] = {}
    for bucket, path_value in raw["destinations"].items():
        destination_path = _expand_path(path_value)
        destination_path.relative_to(destination_root)
        destinations[bucket] = destination_path

    rules = {
        bucket: tuple(ext.lower() for ext in extensions)
        for bucket, extensions in raw["rules"].items()
    }

    runtime = raw.get("runtime", {})
    log_file = _expand_path(runtime.get("log_file", "~/Desktop/automation-lab/logs/downloads-housekeeping.log"))
    state_file = _expand_path(runtime.get("state_file", "~/Desktop/automation-lab/state/downloads-housekeeping-last-run.json"))
    collision_strategy = raw.get("safety", {}).get("collision_strategy", "rename")

    if collision_strategy not in {"rename", "skip", "error"}:
        raise ValueError(f"Unsupported collision strategy: {collision_strategy}")

    return Config(
        source_dir=source_dir,
        min_age_hours=min_age_hours,
        destination_root=destination_root,
        destinations=destinations,
        rules=rules,
        collision_strategy=collision_strategy,
        log_file=log_file,
        state_file=state_file,
    )
