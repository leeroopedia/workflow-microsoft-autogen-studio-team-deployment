#!/usr/bin/env python3
"""
Deploy Team - Deploy a team configuration for production use.

This script corresponds to Step 6 of the Studio Team Deployment workflow.
It provides multiple deployment paths: programmatic execution via TeamManager,
lightweight serving via LiteStudio, or batch task execution.

Usage:
    # Run a team on a single task
    python scripts/deploy_team.py --team config/teams/calculator_team.json \
        --task "What is 100 / 4?"

    # Serve a team via LiteStudio
    python scripts/deploy_team.py --team config/teams/calculator_team.json \
        --serve --port 8080

    # Run in batch mode from a task file
    python scripts/deploy_team.py --team config/teams/calculator_team.json \
        --tasks-file tasks.txt

    # Show help
    python scripts/deploy_team.py --help

Requires:
    OPENAI_API_KEY environment variable must be set.
"""

import argparse
import asyncio
import json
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


async def run_single_task(team_path: str, task: str) -> None:
    """Execute a single task using TeamManager.

    Args:
        team_path: Path to team configuration.
        task: Task string to execute.
    """
    from autogen_agentchat.base import TaskResult
    from src.deployment.team_manager import TeamManager

    manager = TeamManager()

    print(f"Running task: {task}")
    print("-" * 40)

    async for event in manager.run_stream(task=task, team_config=team_path):
        if isinstance(event, TaskResult):
            print(f"\n{'='*40}")
            print(f"Stop reason: {event.stop_reason}")
            print(f"Messages: {len(event.messages)}")
        else:
            source = getattr(event, "source", "system")
            content = getattr(event, "content", str(event))
            if isinstance(content, str):
                print(f"[{source}]: {content[:200]}")


async def run_batch_tasks(team_path: str, tasks_file: str) -> None:
    """Execute multiple tasks from a file.

    Args:
        team_path: Path to team configuration.
        tasks_file: Path to file with one task per line.
    """
    from src.deployment.team_manager import TeamManager

    tasks_path = Path(tasks_file)
    if not tasks_path.exists():
        logger.error("Tasks file not found: %s", tasks_file)
        return

    tasks = [
        line.strip()
        for line in tasks_path.read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]

    logger.info("Running %d tasks from %s", len(tasks), tasks_file)
    manager = TeamManager()

    results = []
    for i, task in enumerate(tasks, 1):
        print(f"\n[Task {i}/{len(tasks)}] {task}")
        print("-" * 40)

        result = await manager.run(task=task, team_config=team_path)
        results.append(
            {
                "task": task,
                "stop_reason": result.stop_reason,
                "message_count": len(result.messages),
            }
        )
        print(f"  -> {result.stop_reason} ({len(result.messages)} messages)")

    # Summary
    print(f"\n{'='*40}")
    print(f"Batch complete: {len(results)} tasks processed")
    output_file = "batch_results.json"
    with open(output_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Results saved to {output_file}")


def serve_team(team_path: str, host: str, port: int) -> None:
    """Serve a team via LiteStudio.

    Args:
        team_path: Path to team configuration.
        host: Server bind address.
        port: Server listen port.
    """
    from src.deployment.lite_studio import LiteStudio

    logger.info("Serving team from %s on %s:%d", team_path, host, port)
    studio = LiteStudio(team=team_path, host=host, port=port)

    try:
        studio.start()
    except KeyboardInterrupt:
        logger.info("Shutting down")
        studio.stop()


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

    # Execution modes
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        "--task",
        help="Single task to execute",
    )
    mode_group.add_argument(
        "--tasks-file",
        help="Path to file with one task per line",
    )
    mode_group.add_argument(
        "--serve",
        action="store_true",
        help="Serve team via LiteStudio HTTP endpoint",
    )

    # Server options
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Server bind address (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8080,
        help="Server listen port (default: 8080)",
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

    if args.task:
        asyncio.run(run_single_task(args.team, args.task))
    elif args.tasks_file:
        asyncio.run(run_batch_tasks(args.team, args.tasks_file))
    elif args.serve:
        serve_team(args.team, args.host, args.port)


if __name__ == "__main__":
    main()
