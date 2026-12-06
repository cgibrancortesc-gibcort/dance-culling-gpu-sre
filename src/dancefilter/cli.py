"""Command-line entry point: ``dancefilter <command> [options]``.

Subcommands are added per phase (e.g. ``doctor`` and ``ingest`` in Phase 0).
"""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from pathlib import Path

from dancefilter import __version__
from dancefilter.config import ConfigError, load_config
from dancefilter.logging_setup import configure_logging

log = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dancefilter",
        description="GPU-aware culling pipeline for stage dance photography.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("--config", type=Path, help="path to a YAML config file")
    parser.add_argument("--log-level", default="INFO", help="DEBUG, INFO, WARNING, ...")
    parser.add_argument("--log-format", choices=["json", "text"], default="text")
    sub = parser.add_subparsers(dest="command", metavar="<command>")
    sub.add_parser("show-config", help="print the effective configuration and exit")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(level=args.log_level, fmt=args.log_format)

    try:
        config = load_config(args.config)
    except ConfigError as exc:
        log.error("invalid configuration", extra={"error": str(exc)})
        return 2

    if args.command == "show-config":
        print(config)
        return 0

    parser.print_help()
    return 0
