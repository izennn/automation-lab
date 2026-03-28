from __future__ import annotations

import argparse
from pathlib import Path

from .engine import run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Downloads housekeeping automation")
    parser.add_argument(
        "command",
        choices=["scan", "report", "apply"],
        help="scan and report the planned moves, or apply them",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="path to a TOML config file",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return run(command=args.command, config_path=args.config)
