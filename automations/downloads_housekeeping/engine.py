from __future__ import annotations

from pathlib import Path

from .executor import apply_plan, configure_logging, report_text, write_state
from .planner import build_plan
from .rules import load_config


DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "downloads-housekeeping.toml"


def run(command: str, config_path: Path | None = None) -> int:
    config = load_config(config_path or DEFAULT_CONFIG)
    logger = configure_logging(config.log_file)
    plan = build_plan(config)

    if command == "scan":
        print(report_text(plan))
        write_state(plan, [], config)
        return 0

    if command == "report":
        print(report_text(plan))
        write_state(plan, [], config)
        return 0

    if command == "apply":
        applied = apply_plan(plan, config, logger)
        print(report_text(plan))
        print(f"Applied moves: {len(applied)}")
        write_state(plan, applied, config)
        return 0

    raise ValueError(f"Unsupported command: {command}")
