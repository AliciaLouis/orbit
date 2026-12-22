"""OWNER: Member 1. Entry point: starts the MCP server over stdio."""
from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence

from .config import Settings
from .container import build_container
from .features.mcp_server.configure import SUPPORTED_CLIENTS, render_client_config
from .features.mcp_server.server import create_server


def _positive_int(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if value <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="memorybrain-mcp",
        description="Start the MemoryBrain MCP server over stdio or print IDE client configs.",
    )
    parser.add_argument(
        "--db",
        dest="db_path",
        default=None,
        help="Path to the SQLite database file (overrides MEMORYBRAIN_DB).",
    )
    parser.add_argument(
        "--token-budget",
        dest="token_budget",
        type=_positive_int,
        default=None,
        help="Default recall token budget (overrides MEMORYBRAIN_TOKEN_BUDGET).",
    )
    parser.add_argument(
        "--print-config",
        dest="print_config",
        choices=SUPPORTED_CLIENTS,
        default=None,
        help="Print a ready-to-paste MCP config snippet for the given IDE client and exit.",
    )
    return parser.parse_args(argv)


def _configure_logging() -> None:
    # MCP stdio transport uses stdout exclusively for JSON-RPC messages.
    logging.basicConfig(
        level=logging.INFO,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    env = Settings.from_env()
    budget = args.token_budget if args.token_budget is not None else env.default_token_budget

    if args.print_config:
        print(
            render_client_config(
                args.print_config,
                db_path=args.db_path,
                token_budget=budget,
            )
        )
        return

    _configure_logging()
    settings = Settings(
        db_path=args.db_path if args.db_path is not None else env.db_path,
        default_token_budget=budget,
        dashboard_port=env.dashboard_port,
    )

    try:
        with build_container(settings) as container:
            create_server(container).run()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
