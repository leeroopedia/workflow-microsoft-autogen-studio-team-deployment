"""
Team Exporter - Export and validate team configurations.

This module handles serializing team configurations to JSON files for
version control, sharing, and deployment. It corresponds to AutoGen Studio's
export functionality (Step 5 of the deployment workflow).

Usage:
    from src.export.serializer import TeamExporter

    exporter = TeamExporter()
    exporter.export("config/teams/my_team.json", "exports/my_team_v2.json")
    exporter.validate("exports/my_team_v2.json")
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Required fields in a valid component configuration
REQUIRED_COMPONENT_FIELDS = {"provider", "component_type", "config"}
VALID_COMPONENT_TYPES = {"team", "agent", "model", "tool", "termination", "workbench"}
VALID_TEAM_PROVIDERS = {
    "autogen_agentchat.teams.RoundRobinGroupChat",
    "autogen_agentchat.teams.SelectorGroupChat",
    "autogen_agentchat.teams.Swarm",
}


class ValidationError:
    """Represents a validation issue found in a team configuration."""

    def __init__(self, path: str, message: str, severity: str = "error") -> None:
        self.path = path
        self.message = message
        self.severity = severity

    def __repr__(self) -> str:
        return f"[{self.severity.upper()}] {self.path}: {self.message}"


class TeamExporter:
    """Export and validate team configurations for deployment.

    Handles reading, validating, and writing team configuration JSON files
    that are compatible with AutoGen Studio's ComponentModel format.

    Example:
        exporter = TeamExporter()

        # Validate a configuration
        errors = exporter.validate("config/teams/my_team.json")
        if not errors:
            print("Configuration is valid!")

        # Export with validation
        exporter.export(
            source="config/teams/my_team.json",
            destination="exports/my_team.json",
        )
    """

    @staticmethod
    def load(path: str) -> Dict[str, Any]:
        """Load a team configuration from a JSON file.

        Args:
            path: Path to the team configuration file.

        Returns:
            Parsed configuration dictionary.

        Raises:
            FileNotFoundError: If the file does not exist.
            json.JSONDecodeError: If the file is not valid JSON.
        """
        file_path = Path(path)
        if not file_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {path}")
        with open(file_path) as f:
            return json.load(f)

    @staticmethod
    def save(config: Dict[str, Any], path: str) -> None:
        """Save a team configuration to a JSON file.

        Args:
            config: Team configuration dictionary.
            path: Destination file path.
        """
        dest = Path(path)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "w") as f:
            json.dump(config, f, indent=2)
        logger.info("Configuration saved to %s", path)

    def validate(self, config_or_path: Any) -> List[ValidationError]:
        """Validate a team configuration for completeness and correctness.

        Checks that all required fields are present, component types are valid,
        and participants are properly configured.

        Args:
            config_or_path: Configuration dict or path to JSON file.

        Returns:
            List of ValidationError objects. Empty list means valid.
        """
        if isinstance(config_or_path, (str, Path)):
            config = self.load(str(config_or_path))
        else:
            config = config_or_path

        errors: List[ValidationError] = []
        self._validate_component(config, "root", errors)
        return errors

    def _validate_component(
        self,
        component: Dict[str, Any],
        path: str,
        errors: List[ValidationError],
    ) -> None:
        """Recursively validate a component configuration."""
        # Check required fields
        for field in REQUIRED_COMPONENT_FIELDS:
            if field not in component:
                errors.append(
                    ValidationError(path, f"Missing required field: '{field}'")
                )

        component_type = component.get("component_type")
        if component_type and component_type not in VALID_COMPONENT_TYPES:
            errors.append(
                ValidationError(
                    path,
                    f"Unknown component_type: '{component_type}'. "
                    f"Expected one of: {VALID_COMPONENT_TYPES}",
                    severity="warning",
                )
            )

        # Validate team-specific fields
        if component_type == "team":
            config = component.get("config", {})
            participants = config.get("participants", [])
            if not participants:
                errors.append(
                    ValidationError(
                        f"{path}.config.participants",
                        "Team must have at least one participant.",
                    )
                )

            # Validate each participant
            for i, participant in enumerate(participants):
                self._validate_component(
                    participant, f"{path}.participants[{i}]", errors
                )

            # Validate termination condition if present
            termination = config.get("termination_condition")
            if termination:
                self._validate_component(
                    termination, f"{path}.termination_condition", errors
                )

        # Validate agent-specific fields
        if component_type == "agent":
            config = component.get("config", {})
            if "name" not in config:
                errors.append(
                    ValidationError(f"{path}.config", "Agent must have a 'name'.")
                )
            if "model_client" not in config:
                errors.append(
                    ValidationError(
                        f"{path}.config",
                        "Agent must have a 'model_client'.",
                        severity="warning",
                    )
                )

    def export(
        self,
        source: str,
        destination: str,
        validate_first: bool = True,
    ) -> Dict[str, Any]:
        """Export a team configuration with optional validation.

        Args:
            source: Path to the source team configuration.
            destination: Path to write the exported configuration.
            validate_first: Whether to validate before exporting.

        Returns:
            The exported configuration dict.

        Raises:
            ValueError: If validation fails and validate_first is True.
        """
        config = self.load(source)

        if validate_first:
            errors = self.validate(config)
            actual_errors = [e for e in errors if e.severity == "error"]
            if actual_errors:
                error_msgs = "\n".join(str(e) for e in actual_errors)
                raise ValueError(
                    f"Configuration validation failed:\n{error_msgs}"
                )
            warnings = [e for e in errors if e.severity == "warning"]
            for w in warnings:
                logger.warning("%s", w)

        self.save(config, destination)
        logger.info("Exported %s -> %s", source, destination)
        return config
