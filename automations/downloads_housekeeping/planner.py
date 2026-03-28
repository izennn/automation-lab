from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

from .rules import Config


@dataclass(frozen=True)
class Candidate:
    source: Path
    bucket: str
    destination: Path
    age_hours: float


@dataclass(frozen=True)
class SkipReason:
    source: Path
    reason: str


@dataclass(frozen=True)
class Plan:
    candidates: list[Candidate]
    skips: list[SkipReason]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _file_age_hours(path: Path) -> float:
    modified = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return (_now() - modified) / timedelta(hours=1)


def _classify(path: Path, config: Config) -> str | None:
    extension = path.suffix.lower()
    for bucket, extensions in config.rules.items():
        if extension in extensions:
            return bucket
    return "other" if "other" in config.destinations else None


def build_plan(config: Config) -> Plan:
    candidates: list[Candidate] = []
    skips: list[SkipReason] = []

    if not config.source_dir.exists():
        raise FileNotFoundError(f"Source directory does not exist: {config.source_dir}")

    for path in sorted(iter_files(config.source_dir)):
        age_hours = _file_age_hours(path)
        if age_hours < config.min_age_hours:
            skips.append(SkipReason(source=path, reason=f"too_recent:{age_hours:.1f}h"))
            continue

        bucket = _classify(path, config)
        if bucket is None:
            skips.append(SkipReason(source=path, reason="no_matching_rule"))
            continue

        destination_dir = config.destinations[bucket]
        destination = destination_dir / path.name
        candidates.append(
            Candidate(
                source=path,
                bucket=bucket,
                destination=destination,
                age_hours=age_hours,
            )
        )

    return Plan(candidates=candidates, skips=skips)


def iter_files(root: Path) -> Iterable[Path]:
    for path in root.iterdir():
        if path.name.startswith("."):
            continue
        if path.is_file():
            yield path
