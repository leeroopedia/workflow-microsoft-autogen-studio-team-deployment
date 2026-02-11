"""Tests for the TeamComposer module."""

import json
import tempfile
from pathlib import Path

import pytest

from src.team_builder.composer import TeamComposer


def _make_agent(name: str = "test_agent") -> dict:
    """Create a minimal agent config for testing."""
    return {
        "provider": "autogen_agentchat.agents.AssistantAgent",
        "component_type": "agent",
        "version": 1,
        "component_version": 1,
        "config": {"name": name},
    }


def _make_termination() -> dict:
    """Create a minimal termination config for testing."""
    return {
        "provider": "autogen_agentchat.conditions.MaxMessageTermination",
        "component_type": "termination",
        "version": 1,
        "component_version": 1,
        "config": {"max_messages": 5},
    }


class TestTeamComposer:
    """Tests for TeamComposer class."""

    def test_roundrobin_team(self) -> None:
        """Should compose a RoundRobinGroupChat team."""
        team = (
            TeamComposer()
            .set_team_type("RoundRobinGroupChat")
            .add_participant(_make_agent())
            .compose()
        )
        assert team["provider"] == "autogen_agentchat.teams.RoundRobinGroupChat"
        assert len(team["config"]["participants"]) == 1

    def test_selector_team_requires_model(self) -> None:
        """SelectorGroupChat should require a model_client."""
        with pytest.raises(ValueError, match="model_client"):
            (
                TeamComposer()
                .set_team_type("SelectorGroupChat")
                .add_participant(_make_agent())
                .compose()
            )

    def test_selector_team_with_model(self) -> None:
        """SelectorGroupChat should work with model_client."""
        model = {"provider": "test.Model", "config": {"model": "gpt-4o-mini"}}
        team = (
            TeamComposer()
            .set_team_type("SelectorGroupChat")
            .add_participant(_make_agent())
            .set_model_client(model)
            .compose()
        )
        assert team["provider"] == "autogen_agentchat.teams.SelectorGroupChat"
        assert "model_client" in team["config"]

    def test_no_participants_error(self) -> None:
        """Should raise error if no participants added."""
        with pytest.raises(ValueError, match="at least one participant"):
            TeamComposer().compose()

    def test_invalid_team_type(self) -> None:
        """Should raise error for unknown team type."""
        with pytest.raises(ValueError, match="Unknown team type"):
            TeamComposer().set_team_type("InvalidType")

    def test_multiple_participants(self) -> None:
        """Should support multiple participants."""
        team = (
            TeamComposer()
            .add_participant(_make_agent("agent1"))
            .add_participant(_make_agent("agent2"))
            .compose()
        )
        assert len(team["config"]["participants"]) == 2

    def test_termination_condition(self) -> None:
        """Should include termination condition in config."""
        team = (
            TeamComposer()
            .add_participant(_make_agent())
            .set_termination(_make_termination())
            .compose()
        )
        assert "termination_condition" in team["config"]

    def test_set_description_and_label(self) -> None:
        """Should set description and label."""
        team = (
            TeamComposer()
            .add_participant(_make_agent())
            .set_description("My team")
            .set_label("Test Team")
            .compose()
        )
        assert team["description"] == "My team"
        assert team["label"] == "Test Team"

    def test_save_and_load(self, tmp_path: Path) -> None:
        """Should save and load team configs."""
        path = str(tmp_path / "team.json")
        composer = TeamComposer().add_participant(_make_agent())
        saved = composer.save(path)

        loaded = TeamComposer.load(path)
        assert loaded["provider"] == saved["provider"]
        assert len(loaded["config"]["participants"]) == 1

    def test_load_missing_file(self) -> None:
        """Should raise error for missing file."""
        with pytest.raises(FileNotFoundError):
            TeamComposer.load("/nonexistent/file.json")
