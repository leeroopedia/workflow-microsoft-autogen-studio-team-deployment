#!/usr/bin/env python3
"""
Test Team - Run a team interactively in the playground.

This script corresponds to Step 4 of the Studio Team Deployment workflow.
It executes a team configuration against a task and displays the streaming
results, similar to AutoGen Studio's chat playground.

Usage:
    # Test with console output
    python scripts/test_team.py --team config/teams/calculator_team.json \
        --task "What is 25 * 4?"

    # Test with streaming output and stats
    python scripts/test_team.py --team config/teams/travel_team.json \
        --task "Plan a 3-day trip to Tokyo" --stats

    # Show help
    python scripts/test_team.py --help

Requires:
    OPENAI_API_KEY environment variable must be set.
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


async def run_test(team_path: str, task: str, output_stats: bool) -> None:
    """Run a team test with console output.

    Args:
        team_path: Path to team configuration JSON file.
        task: Task string to execute.
        output_stats: Whether to display token usage statistics.
    """
    from src.playground.runner import PlaygroundRunner

    runner = PlaygroundRunner()

    print(f"\n{'='*60}")
    print(f"Team: {team_path}")
    print(f"Task: {task}")
    print(f"{'='*60}\n")

    result = await runner.run_with_console(
        team_config=team_path,
        task=task,
        output_stats=output_stats,
    )

    print(f"\n{'='*60}")
    print(f"Stop reason: {result.stop_reason}")
    print(f"Messages: {len(result.messages)}")
    print(f"{'='*60}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--team",
        required=True,
        help="Path to team configuration JSON file",
    )
    parser.add_argument(
        "--task",
        required=True,
        help="Task description to execute",
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Display token usage statistics",
    )

    args = parser.parse_args()

    if not Path(args.team).exists():
        logger.error("Team file not found: %s", args.team)
        sys.exit(1)

    if not os.environ.get("OPENAI_API_KEY"):
        logger.warning(
            "OPENAI_API_KEY not set. Set it before running: "
            "export OPENAI_API_KEY='your-key'"
        )

    asyncio.run(run_test(args.team, args.task, args.stats))


if __name__ == "__main__":
    main()
