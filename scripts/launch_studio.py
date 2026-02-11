#!/usr/bin/env python3
"""
Launch AutoGen Studio - Start the web UI or lite mode.

This script corresponds to Step 1 of the Studio Team Deployment workflow.
It launches AutoGen Studio with configurable host, port, and mode options.

Usage:
    # Launch full Studio UI
    python scripts/launch_studio.py --mode ui --port 8081

    # Launch lite mode with a specific team
    python scripts/launch_studio.py --mode lite --team config/teams/calculator_team.json

    # Show help
    python scripts/launch_studio.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def launch_ui(host: str, port: int, workers: int, reload: bool) -> None:
    """Launch AutoGen Studio in full UI mode.

    Args:
        host: Server bind address.
        port: Server listen port.
        workers: Number of uvicorn workers.
        reload: Enable auto-reload for development.
    """
    import uvicorn

    logger.info("Launching AutoGen Studio UI on %s:%d", host, port)
    uvicorn.run(
        "autogenstudio.web.app:app",
        host=host,
        port=port,
        workers=workers,
        reload=reload,
    )


def launch_lite(
    host: str, port: int, team: str, session_name: str, auto_open: bool
) -> None:
    """Launch AutoGen Studio in lightweight single-team mode.

    Args:
        host: Server bind address.
        port: Server listen port.
        team: Path to team configuration JSON file.
        session_name: Display name for the session.
        auto_open: Whether to auto-open browser.
    """
    from src.deployment.lite_studio import LiteStudio

    logger.info("Launching LiteStudio on %s:%d", host, port)

    team_path = team if team else None
    studio = LiteStudio(
        team=team_path,
        host=host,
        port=port,
        session_name=session_name,
        auto_open=auto_open,
    )

    try:
        studio.start()
    except KeyboardInterrupt:
        logger.info("Shutting down LiteStudio")
        studio.stop()


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--mode",
        choices=["ui", "lite"],
        default="ui",
        help="Launch mode: 'ui' for full Studio, 'lite' for single-team (default: ui)",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Server bind address (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8081,
        help="Server listen port (default: 8081)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of uvicorn workers (ui mode only, default: 1)",
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload (ui mode only)",
    )
    parser.add_argument(
        "--team",
        default=None,
        help="Path to team configuration JSON (lite mode only)",
    )
    parser.add_argument(
        "--session-name",
        default="Lite Session",
        help="Session display name (lite mode only)",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Don't auto-open browser (lite mode only)",
    )

    args = parser.parse_args()

    if args.mode == "ui":
        launch_ui(args.host, args.port, args.workers, args.reload)
    else:
        launch_lite(
            args.host,
            args.port,
            args.team,
            args.session_name,
            not args.no_browser,
        )


if __name__ == "__main__":
    main()
