"""
Team Manager - Execute and manage multi-agent team lifecycles.

The TeamManager is the core execution engine for deployed teams. It loads
team configurations, creates team instances, and manages streaming execution
with support for cancellation, environment variables, and human-in-the-loop
input.

Usage:
    from src.deployment.team_manager import TeamManager

    manager = TeamManager()
    async for event in manager.run_stream("Plan a trip to Paris", "config/teams/travel.json"):
        print(event)
"""

import asyncio
import json
import logging
import os
import time
from pathlib import Path
from typing import (
    Any,
    AsyncGenerator,
    Callable,
    Dict,
    List,
    Optional,
    Sequence,
    Union,
)

import yaml
from autogen_agentchat.base import TaskResult
from autogen_agentchat.messages import BaseAgentEvent, BaseChatMessage
from autogen_agentchat.teams import BaseGroupChat
from autogen_core import CancellationToken

logger = logging.getLogger(__name__)


class TeamManager:
    """Manage the lifecycle of multi-agent team execution.

    Handles loading team configurations from various formats (JSON, YAML,
    dict), creating team instances, and streaming execution results.

    Example:
        manager = TeamManager()

        # Stream execution
        async for event in manager.run_stream(
            task="What is 25 * 4?",
            team_config="config/teams/calculator_team.json",
        ):
            if isinstance(event, TaskResult):
                print(f"Done: {event.stop_reason}")
            else:
                print(f"Event: {event}")

        # Batch execution
        result = await manager.run(
            task="What is 25 * 4?",
            team_config="config/teams/calculator_team.json",
        )
    """

    def __init__(self) -> None:
        self._team: Optional[BaseGroupChat] = None

    @staticmethod
    def load_from_file(path: Union[str, Path]) -> Dict[str, Any]:
        """Load a team configuration from a JSON or YAML file.

        Args:
            path: Path to the configuration file (.json, .yaml, .yml).

        Returns:
            Parsed configuration dictionary.

        Raises:
            FileNotFoundError: If file does not exist.
            ValueError: If file format is not supported.
        """
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Team config not found: {path}")

        suffix = file_path.suffix.lower()
        with open(file_path) as f:
            if suffix == ".json":
                return json.load(f)
            elif suffix in (".yaml", ".yml"):
                return yaml.safe_load(f)
            else:
                raise ValueError(
                    f"Unsupported file format: {suffix}. Use .json, .yaml, or .yml"
                )

    @staticmethod
    def load_from_directory(directory: Union[str, Path]) -> List[Dict[str, Any]]:
        """Load all team configurations from a directory.

        Args:
            directory: Path to directory containing team config files.

        Returns:
            List of parsed configuration dictionaries.
        """
        dir_path = Path(directory)
        if not dir_path.is_dir():
            raise NotADirectoryError(f"Not a directory: {directory}")

        configs = []
        for ext in ("*.json", "*.yaml", "*.yml"):
            for file_path in sorted(dir_path.glob(ext)):
                try:
                    config = TeamManager.load_from_file(file_path)
                    configs.append(config)
                    logger.info("Loaded team config: %s", file_path.name)
                except Exception as e:
                    logger.warning("Failed to load %s: %s", file_path.name, e)
        return configs

    def _create_team(
        self,
        team_config: Union[str, Path, Dict[str, Any]],
        env_vars: Optional[Dict[str, str]] = None,
    ) -> BaseGroupChat:
        """Create a team instance from configuration.

        Args:
            team_config: Team configuration as file path or dict.
            env_vars: Optional environment variables to set before creation.

        Returns:
            Instantiated BaseGroupChat team.
        """
        # Set environment variables
        original_env: Dict[str, Optional[str]] = {}
        if env_vars:
            for key, value in env_vars.items():
                original_env[key] = os.environ.get(key)
                os.environ[key] = value

        try:
            # Load config if path
            if isinstance(team_config, (str, Path)):
                config = self.load_from_file(team_config)
            else:
                config = team_config

            team = BaseGroupChat.load_component(config)
            logger.info("Team created: %s", config.get("label", "unnamed"))
            return team
        finally:
            # Restore original environment
            if env_vars:
                for key, original_value in original_env.items():
                    if original_value is None:
                        os.environ.pop(key, None)
                    else:
                        os.environ[key] = original_value

    async def run_stream(
        self,
        task: str,
        team_config: Union[str, Path, Dict[str, Any]],
        cancellation_token: Optional[CancellationToken] = None,
        env_vars: Optional[Dict[str, str]] = None,
    ) -> AsyncGenerator[
        Union[BaseAgentEvent, BaseChatMessage, TaskResult], None
    ]:
        """Execute a team on a task with streaming output.

        Creates the team from configuration, runs it on the given task,
        and yields events and messages as they occur.

        Args:
            task: Task description string.
            team_config: Team configuration (file path or dict).
            cancellation_token: Optional token for cancellation.
            env_vars: Optional environment variables for the execution.

        Yields:
            BaseAgentEvent, BaseChatMessage, or TaskResult objects.
        """
        team = self._create_team(team_config, env_vars)
        start_time = time.time()

        logger.info("Starting stream for task: %s", task[:100])

        try:
            async for event in team.run_stream(
                task=task, cancellation_token=cancellation_token
            ):
                yield event
                if isinstance(event, TaskResult):
                    elapsed = time.time() - start_time
                    logger.info(
                        "Stream completed in %.2fs. Stop reason: %s",
                        elapsed,
                        event.stop_reason,
                    )
        finally:
            await self._cleanup(team)

    async def run(
        self,
        task: str,
        team_config: Union[str, Path, Dict[str, Any]],
        cancellation_token: Optional[CancellationToken] = None,
        env_vars: Optional[Dict[str, str]] = None,
    ) -> TaskResult:
        """Execute a team on a task and return the final result.

        Args:
            task: Task description string.
            team_config: Team configuration (file path or dict).
            cancellation_token: Optional token for cancellation.
            env_vars: Optional environment variables for the execution.

        Returns:
            TaskResult with messages and stop_reason.
        """
        team = self._create_team(team_config, env_vars)
        start_time = time.time()

        logger.info("Running task: %s", task[:100])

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
            await self._cleanup(team)

    @staticmethod
    async def _cleanup(team: BaseGroupChat) -> None:
        """Clean up team resources after execution."""
        try:
            participants = team._participants  # noqa: SLF001
            for participant in participants:
                if hasattr(participant, "close"):
                    await participant.close()
        except Exception as e:
            logger.debug("Cleanup warning: %s", e)
