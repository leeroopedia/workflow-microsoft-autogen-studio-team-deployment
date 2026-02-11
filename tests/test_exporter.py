"""Tests for the TeamExporter module."""

import json
from pathlib import Path

import pytest

from src.export.serializer import TeamExporter


def _make_valid_team() -> dict:
    """Create a valid team configuration for testing."""
    return {
        "provider": "autogen_agentchat.teams.RoundRobinGroupChat",
        "component_type": "team",
        "config": {
            "participants": [
                {
                    "provider": "autogen_agentchat.agents.AssistantAgent",
                    "component_type": "agent",
                    "config": {
                        "name": "test_agent",
                        "model_client": {
                            "provider": "autogen_ext.models.openai.OpenAIChatCompletionClient",
                            "component_type": "model",
                            "config": {"model": "gpt-4o-mini"},
                        },
                    },
                }
            ]
        },
    }


class TestTeamExporter:
    """Tests for TeamExporter class."""

    def test_validate_valid_config(self) -> None:
        """Valid config should produce no errors."""
        exporter = TeamExporter()
        errors = exporter.validate(_make_valid_team())
        actual_errors = [e for e in errors if e.severity == "error"]
        assert len(actual_errors) == 0

    def test_validate_missing_fields(self) -> None:
        """Config with missing fields should produce errors."""
        exporter = TeamExporter()
        errors = exporter.validate({"some_field": "value"})
        assert len(errors) > 0

    def test_validate_empty_participants(self) -> None:
        """Team with no participants should produce error."""
        exporter = TeamExporter()
        config = {
            "provider": "test.Team",
            "component_type": "team",
            "config": {"participants": []},
        }
        errors = exporter.validate(config)
        error_msgs = [e.message for e in errors]
        assert any("participant" in msg.lower() for msg in error_msgs)

    def test_validate_agent_no_name(self) -> None:
        """Agent without name should produce error."""
        exporter = TeamExporter()
        config = {
            "provider": "test.Team",
            "component_type": "team",
            "config": {
                "participants": [
                    {
                        "provider": "test.Agent",
                        "component_type": "agent",
                        "config": {},
                    }
                ]
            },
        }
        errors = exporter.validate(config)
        error_msgs = [e.message for e in errors]
        assert any("name" in msg.lower() for msg in error_msgs)

    def test_save_and_load(self, tmp_path: Path) -> None:
        """Should save and load configurations."""
        exporter = TeamExporter()
        config = _make_valid_team()
        path = str(tmp_path / "test_team.json")

        exporter.save(config, path)
        loaded = exporter.load(path)
        assert loaded["provider"] == config["provider"]

    def test_export_with_validation(self, tmp_path: Path) -> None:
        """Export should validate by default."""
        exporter = TeamExporter()
        config = _make_valid_team()
        source = str(tmp_path / "source.json")
        dest = str(tmp_path / "dest.json")

        exporter.save(config, source)
        result = exporter.export(source, dest)
        assert result["provider"] == config["provider"]
        assert Path(dest).exists()

    def test_export_invalid_fails(self, tmp_path: Path) -> None:
        """Export should fail for invalid configs when validation is on."""
        exporter = TeamExporter()
        source = str(tmp_path / "invalid.json")
        dest = str(tmp_path / "dest.json")

        with open(source, "w") as f:
            json.dump({"invalid": True}, f)

        with pytest.raises(ValueError, match="validation failed"):
            exporter.export(source, dest)

    def test_load_missing_file(self) -> None:
        """Should raise error for missing file."""
        with pytest.raises(FileNotFoundError):
            TeamExporter.load("/nonexistent/file.json")
