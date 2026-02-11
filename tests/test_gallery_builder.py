"""Tests for the GalleryBuilder module."""

import json
import tempfile
from pathlib import Path

import pytest

from src.gallery.builder import GalleryBuilder, GalleryConfig, create_default_gallery


class TestGalleryBuilder:
    """Tests for GalleryBuilder class."""

    def test_empty_gallery(self) -> None:
        """Builder should create an empty gallery with metadata."""
        gallery = GalleryBuilder("test-id", "Test Gallery").build()
        assert gallery.id == "test-id"
        assert gallery.name == "Test Gallery"
        assert gallery.teams == []
        assert gallery.agents == []
        assert gallery.models == []

    def test_add_model(self) -> None:
        """Builder should add model components."""
        model = {"provider": "test.Model", "component_type": "model", "config": {}}
        gallery = (
            GalleryBuilder("test", "Test")
            .add_model(model, label="Test Model", description="A test model")
            .build()
        )
        assert len(gallery.models) == 1
        assert gallery.models[0]["label"] == "Test Model"

    def test_add_agent(self) -> None:
        """Builder should add agent components."""
        agent = {"provider": "test.Agent", "component_type": "agent", "config": {}}
        gallery = GalleryBuilder("test", "Test").add_agent(agent).build()
        assert len(gallery.agents) == 1

    def test_add_team(self) -> None:
        """Builder should add team components."""
        team = {"provider": "test.Team", "component_type": "team", "config": {}}
        gallery = GalleryBuilder("test", "Test").add_team(team).build()
        assert len(gallery.teams) == 1

    def test_fluent_chaining(self) -> None:
        """Builder methods should return self for chaining."""
        model = {"provider": "test.Model", "component_type": "model", "config": {}}
        agent = {"provider": "test.Agent", "component_type": "agent", "config": {}}
        gallery = (
            GalleryBuilder("test", "Test")
            .set_metadata(author="tester", version="2.0.0")
            .add_model(model)
            .add_agent(agent)
            .build()
        )
        assert len(gallery.models) == 1
        assert len(gallery.agents) == 1
        assert gallery.metadata.author == "tester"

    def test_set_metadata(self) -> None:
        """Builder should set gallery metadata."""
        gallery = (
            GalleryBuilder("test", "Test")
            .set_metadata(
                author="author",
                version="3.0.0",
                description="desc",
                tags=["tag1"],
                license="Apache-2.0",
            )
            .build()
        )
        assert gallery.metadata.author == "author"
        assert gallery.metadata.version == "3.0.0"
        assert gallery.metadata.description == "desc"
        assert gallery.metadata.tags == ["tag1"]
        assert gallery.metadata.license == "Apache-2.0"


class TestGalleryConfig:
    """Tests for GalleryConfig class."""

    def test_to_dict(self) -> None:
        """Gallery should serialize to dictionary."""
        gallery = GalleryBuilder("test", "Test").build()
        d = gallery.to_dict()
        assert d["id"] == "test"
        assert "components" in d
        assert "teams" in d["components"]

    def test_save_and_load(self, tmp_path: Path) -> None:
        """Gallery should save to and load from JSON file."""
        gallery = GalleryBuilder("test", "Test").build()
        path = str(tmp_path / "gallery.json")
        gallery.save(path)

        with open(path) as f:
            data = json.load(f)
        assert data["id"] == "test"
        assert data["name"] == "Test"


class TestCreateDefaultGallery:
    """Tests for the create_default_gallery function."""

    def test_default_gallery_has_components(self) -> None:
        """Default gallery should contain pre-built components."""
        gallery = create_default_gallery()
        assert len(gallery.models) >= 2
        assert len(gallery.agents) >= 2
        assert len(gallery.teams) >= 2
        assert len(gallery.tools) >= 1
        assert len(gallery.terminations) >= 1
