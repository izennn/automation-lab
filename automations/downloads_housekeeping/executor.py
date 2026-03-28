from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
import json
import logging
from pathlib import Path

from .planner import Candidate, Plan
from .rules import Config


def configure_logging(log_file: Path) -> logging.Logger:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("downloads_housekeeping")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    handler = logging.FileHandler(log_file)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    return logger


def report_text(plan: Plan) -> str:
    lines: list[str] = []
    lines.append(f"Planned moves: {len(plan.candidates)}")
    for candidate in plan.candidates:
        lines.append(
            f"  [{candidate.bucket}] {candidate.source} -> {candidate.destination} ({candidate.age_hours:.1f}h old)"
        )

    lines.append(f"Skipped: {len(plan.skips)}")
    for skip in plan.skips:
        lines.append(f"  {skip.source} ({skip.reason})")

    return "\n".join(lines)


def apply_plan(plan: Plan, config: Config, logger: logging.Logger) -> list[Candidate]:
    applied: list[Candidate] = []
    for candidate in plan.candidates:
        destination = resolve_collision(candidate.destination, config.collision_strategy)
        destination.parent.mkdir(parents=True, exist_ok=True)
        candidate.source.rename(destination)
        logger.info("moved source=%s destination=%s bucket=%s", candidate.source, destination, candidate.bucket)
        applied.append(
            Candidate(
                source=candidate.source,
                bucket=candidate.bucket,
                destination=destination,
                age_hours=candidate.age_hours,
            )
        )
    return applied


def resolve_collision(path: Path, strategy: str) -> Path:
    if not path.exists():
        return path
    if strategy == "skip":
        raise FileExistsError(f"Destination exists and collision strategy is skip: {path}")
    if strategy == "error":
        raise FileExistsError(f"Destination exists: {path}")

    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}-{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def write_state(plan: Plan, applied: list[Candidate], config: Config) -> None:
    config.state_file.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "planned": [serialize_candidate(item) for item in plan.candidates],
        "skips": [serialize_skip(skip) for skip in plan.skips],
        "applied": [serialize_candidate(item) for item in applied],
    }
    config.state_file.write_text(json.dumps(payload, indent=2) + "\n")


def serialize_candidate(candidate: Candidate) -> dict[str, object]:
    return {
        "source": str(candidate.source),
        "bucket": candidate.bucket,
        "destination": str(candidate.destination),
        "age_hours": round(candidate.age_hours, 2),
    }


def serialize_skip(skip) -> dict[str, object]:
    payload = asdict(skip)
    payload["source"] = str(skip.source)
    return payload
