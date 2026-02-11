"""
Team Composer - Programmatically compose multi-agent teams from components.

This module mirrors the visual team builder in AutoGen Studio, providing
a programmatic interface for assembling agent teams from gallery components.
Teams can be composed using RoundRobin, Selector, or Swarm orchestration
patterns.

Usage:
    from src.team_builder.composer import TeamComposer

    composer = TeamComposer()
    team_config = (
        composer
        .set_team_type("RoundRobinGroupChat")
        .add_participant(agent_config)
        .set_termination(termination_config)
        .compose()
    )
"""

import json
import logging
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Supported team orchestration patterns
TEAM_PROVIDERS = {
    "RoundRobinGroupChat": "autogen_agentchat.teams.RoundRobinGroupChat",
    "SelectorGroupChat": "autogen_agentchat.teams.SelectorGroupChat",
    "Swarm": "autogen_agentchat.teams.Swarm",
}


class TeamComposer:
    """Programmatic team builder that mirrors AutoGen Studio's visual interface.

    Provides a fluent API for composing multi-agent teams by selecting
    a team type, adding participants, and configuring termination conditions.

    Example:
        team = (
            TeamComposer()
            .set_team_type("RoundRobinGroupChat")
            .set_description("My analysis team")
            .add_participant(analyst_agent)
            .add_participant(reviewer_agent)
            .set_termination(termination_condition)
            .compose()
        )
    """

    def __init__(self) -> None:
        self._team_type: str = "RoundRobinGroupChat"
        self._participants: List[Dict[str, Any]] = []
        self._termination: Optional[Dict[str, Any]] = None
        self._model_client: Optional[Dict[str, Any]] = None
        self._description: str = ""
        self._label: str = ""
        self._max_turns: Optional[int] = None
        self._emit_team_events: bool = False

    def set_team_type(self, team_type: str) -> "TeamComposer":
        """Set the team orchestration pattern.

        Args:
            team_type: One of 'RoundRobinGroupChat', 'SelectorGroupChat', 'Swarm'.

        Returns:
            Self for chaining.

        Raises:
            ValueError: If team_type is not recognized.
        """
        if team_type not in TEAM_PROVIDERS:
            raise ValueError(
                f"Unknown team type '{team_type}'. "
                f"Supported types: {list(TEAM_PROVIDERS.keys())}"
            )
        self._team_type = team_type
        return self

    def set_description(self, description: str) -> "TeamComposer":
        """Set a human-readable description for the team."""
        self._description = description
        return self

    def set_label(self, label: str) -> "TeamComposer":
        """Set a display label for the team."""
        self._label = label
        return self

    def add_participant(self, agent: Dict[str, Any]) -> "TeamComposer":
        """Add an agent participant to the team.

        Args:
            agent: Agent component configuration dict with 'provider',
                   'component_type', and 'config' keys.

        Returns:
            Self for chaining.
        """
        self._participants.append(deepcopy(agent))
        return self

    def set_termination(self, termination: Dict[str, Any]) -> "TeamComposer":
        """Set the termination condition for the team.

        Args:
            termination: Termination condition component configuration.

        Returns:
            Self for chaining.
        """
        self._termination = deepcopy(termination)
        return self

    def set_model_client(self, model_client: Dict[str, Any]) -> "TeamComposer":
        """Set the model client for speaker selection (SelectorGroupChat only).

        Args:
            model_client: Model client component configuration.

        Returns:
            Self for chaining.
        """
        self._model_client = deepcopy(model_client)
        return self

    def set_max_turns(self, max_turns: int) -> "TeamComposer":
        """Set maximum number of turns for team execution."""
        self._max_turns = max_turns
        return self

    def compose(self) -> Dict[str, Any]:
        """Build and return the complete team configuration.

        Returns:
            Team configuration dict compatible with AutoGen Studio's
            ComponentModel format.

        Raises:
            ValueError: If required components are missing.
        """
        if not self._participants:
            raise ValueError("Team must have at least one participant.")

        if self._team_type == "SelectorGroupChat" and not self._model_client:
            raise ValueError(
                "SelectorGroupChat requires a model_client for speaker selection."
            )

        provider = TEAM_PROVIDERS[self._team_type]

        config: Dict[str, Any] = {
            "participants": self._participants,
            "emit_team_events": self._emit_team_events,
        }

        if self._termination:
            config["termination_condition"] = self._termination

        if self._max_turns is not None:
            config["max_turns"] = self._max_turns

        if self._model_client and self._team_type == "SelectorGroupChat":
            config["model_client"] = self._model_client

        team_config = {
            "provider": provider,
            "component_type": "team",
            "version": 1,
            "component_version": 1,
            "description": self._description or f"A {self._team_type} team.",
            "label": self._label or self._team_type,
            "config": config,
        }

        logger.info(
            "Composed %s team with %d participants",
            self._team_type,
            len(self._participants),
        )
        return team_config

    def save(self, path: str) -> Dict[str, Any]:
        """Compose the team and save to a JSON file.

        Args:
            path: File path to save the team configuration.

        Returns:
            The composed team configuration dict.
        """
        team_config = self.compose()
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(team_config, f, indent=2)
        logger.info("Team configuration saved to %s", path)
        return team_config

    @staticmethod
    def load(path: str) -> Dict[str, Any]:
        """Load a team configuration from a JSON file.

        Args:
            path: Path to team configuration JSON file.

        Returns:
            Team configuration dict.

        Raises:
            FileNotFoundError: If the file does not exist.
        """
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Team configuration not found: {path}")
        with open(file_path) as f:
            return json.load(f)
