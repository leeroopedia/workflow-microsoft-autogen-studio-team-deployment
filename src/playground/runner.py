"""
Playground Runner - Test multi-agent teams interactively.

This module provides the programmatic equivalent of AutoGen Studio's
chat playground, allowing you to run teams against tasks and observe
the streaming agent interactions.

Usage:
    from src.playground.runner import PlaygroundRunner

    runner = PlaygroundRunner()
    result = await runner.run("config/teams/calculator_team.json", "What is 15 * 7?")
"""

import asyncio
import json
import logging
import time
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Sequence, Union

from autogen_agentchat.base import TaskResult
from autogen_agentchat.messages import BaseAgentEvent, BaseChatMessage
from autogen_agentchat.teams import BaseGroupChat
from autogen_agentchat.ui import Console
from autogen_core import CancellationToken

logger = logging.getLogger(__name__)


class PlaygroundRunner:
    """Interactive runner for testing multi-agent teams.

    Supports both batch execution (run) and streaming execution (run_stream)
    with real-time output of agent messages.

    Example:
        runner = PlaygroundRunner()

        # Batch run
        result = await runner.run("config/teams/my_team.json", "Analyze this data")

        # Streaming run with console output
        result = await runner.run_with_console(
            "config/teams/my_team.json", "Analyze this data"
        )
    """

    def __init__(self) -> None:
        self._team: Optional[BaseGroupChat] = None

    @staticmethod
    def load_team_config(
        team_config: Union[str, Path, Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Load team configuration from file path or dict.

        Args:
            team_config: Path to JSON/YAML file or configuration dict.

        Returns:
            Team configuration dictionary.
        """
        if isinstance(team_config, (str, Path)):
            path = Path(team_config)
            if not path.exists():
                raise FileNotFoundError(f"Team config not found: {path}")
            with open(path) as f:
                return json.load(f)
        return team_config

    def _create_team(self, config: Dict[str, Any]) -> BaseGroupChat:
        """Create a team instance from a component configuration.

        Args:
            config: Team component configuration with 'provider' and 'config' keys.

        Returns:
            Instantiated BaseGroupChat team.
        """
        team = BaseGroupChat.load_component(config)
        logger.info("Created team: %s", config.get("label", "unnamed"))
        return team

    async def run(
        self,
        team_config: Union[str, Path, Dict[str, Any]],
        task: str,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> TaskResult:
        """Execute a team on a task and return the final result.

        Args:
            team_config: Team configuration (file path or dict).
            task: Task description string.
            cancellation_token: Optional token for cancellation.

        Returns:
            TaskResult with messages and stop_reason.
        """
        config = self.load_team_config(team_config)
        team = self._create_team(config)

        logger.info("Running task: %s", task[:100])
        start_time = time.time()

        try:
            result = await team.run(
                task=task, cancellation_token=cancellation_token
            )
            elapsed = time.time() - start_time
            logger.info(
                "Task completed in %.2fs with %d messages. Stop reason: %s",
                elapsed,
                len(result.messages),
                result.stop_reason,
            )
            return result
        finally:
            await self._cleanup_agents(team)

    async def run_stream(
        self,
        team_config: Union[str, Path, Dict[str, Any]],
        task: str,
        cancellation_token: Optional[CancellationToken] = None,
    ) -> AsyncGenerator[
        Union[BaseAgentEvent, BaseChatMessage, TaskResult], None
    ]:
        """Execute a team on a task with streaming output.

        Yields individual agent events and messages as they occur,
        followed by the final TaskResult.

        Args:
            team_config: Team configuration (file path or dict).
            task: Task description string.
            cancellation_token: Optional token for cancellation.

        Yields:
            BaseAgentEvent, BaseChatMessage, or TaskResult objects.
        """
        config = self.load_team_config(team_config)
        team = self._create_team(config)

        logger.info("Streaming task: %s", task[:100])

        try:
            async for message in team.run_stream(
                task=task, cancellation_token=cancellation_token
            ):
                yield message
        finally:
            await self._cleanup_agents(team)

    async def run_with_console(
        self,
        team_config: Union[str, Path, Dict[str, Any]],
        task: str,
        output_stats: bool = True,
    ) -> TaskResult:
        """Execute a team with formatted console output.

        Uses AutoGen's Console utility to render agent messages
        in a human-readable format with optional statistics.

        Args:
            team_config: Team configuration (file path or dict).
            task: Task description string.
            output_stats: Whether to display token usage statistics.

        Returns:
            TaskResult from the completed run.
        """
        config = self.load_team_config(team_config)
        team = self._create_team(config)

        logger.info("Running with console output: %s", task[:100])

        try:
            stream = team.run_stream(task=task)
            result = await Console(stream, output_stats=output_stats)
            return result
        finally:
            await self._cleanup_agents(team)

    @staticmethod
    async def _cleanup_agents(team: BaseGroupChat) -> None:
        """Clean up agent resources after execution."""
        try:
            participants = team._participants  # noqa: SLF001
            for participant in participants:
                if hasattr(participant, "close"):
                    await participant.close()
        except Exception as e:
            logger.debug("Agent cleanup warning: %s", e)
