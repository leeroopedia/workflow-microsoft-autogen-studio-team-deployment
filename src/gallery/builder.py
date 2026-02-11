"""
Gallery Builder - Configure reusable component galleries for AutoGen Studio.

The GalleryBuilder provides a fluent API for assembling component galleries
containing agents, models, tools, termination conditions, and team templates.
These galleries serve as the building blocks for visual team composition in
AutoGen Studio.

Usage:
    from src.gallery.builder import GalleryBuilder, create_default_gallery

    # Build a custom gallery
    gallery = (
        GalleryBuilder(gallery_id="my-gallery", name="My Gallery")
        .add_model(model_config, label="GPT-4o", description="OpenAI GPT-4o model")
        .add_agent(agent_config, label="Research Agent", description="Searches the web")
        .add_team(team_config, label="Research Team", description="Multi-agent research team")
        .build()
    )
"""

import json
import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class GalleryMetadata:
    """Metadata for a component gallery."""

    author: str = ""
    version: str = "1.0.0"
    description: str = ""
    tags: List[str] = field(default_factory=list)
    license: str = "MIT"
    category: str = "general"


@dataclass
class GalleryConfig:
    """Complete gallery configuration with all components."""

    id: str
    name: str
    url: Optional[str] = None
    metadata: GalleryMetadata = field(default_factory=GalleryMetadata)
    teams: List[Dict[str, Any]] = field(default_factory=list)
    agents: List[Dict[str, Any]] = field(default_factory=list)
    models: List[Dict[str, Any]] = field(default_factory=list)
    tools: List[Dict[str, Any]] = field(default_factory=list)
    terminations: List[Dict[str, Any]] = field(default_factory=list)
    workbenches: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize gallery to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "url": self.url,
            "metadata": {
                "author": self.metadata.author,
                "version": self.metadata.version,
                "description": self.metadata.description,
                "tags": self.metadata.tags,
                "license": self.metadata.license,
                "category": self.metadata.category,
            },
            "components": {
                "teams": self.teams,
                "agents": self.agents,
                "models": self.models,
                "tools": self.tools,
                "terminations": self.terminations,
                "workbenches": self.workbenches,
            },
        }

    def save(self, path: str) -> None:
        """Save gallery configuration to a JSON file."""
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
        logger.info("Gallery saved to %s", path)


class GalleryBuilder:
    """Fluent builder for assembling component galleries.

    The GalleryBuilder follows the builder pattern, allowing you to chain
    method calls to add components and then finalize with .build().

    Example:
        gallery = (
            GalleryBuilder("my-gallery", "My Gallery")
            .set_metadata(author="team", version="1.0.0")
            .add_model(model_component, "GPT-4o Mini", "Fast OpenAI model")
            .add_agent(agent_component, "Assistant", "General-purpose agent")
            .build()
        )
    """

    def __init__(self, gallery_id: str, name: str, url: Optional[str] = None) -> None:
        self._id = gallery_id
        self._name = name
        self._url = url
        self._metadata = GalleryMetadata()
        self._teams: List[Dict[str, Any]] = []
        self._agents: List[Dict[str, Any]] = []
        self._models: List[Dict[str, Any]] = []
        self._tools: List[Dict[str, Any]] = []
        self._terminations: List[Dict[str, Any]] = []
        self._workbenches: List[Dict[str, Any]] = []

    def set_metadata(
        self,
        author: str = "",
        version: str = "1.0.0",
        description: str = "",
        tags: Optional[List[str]] = None,
        license: str = "MIT",
        category: str = "general",
    ) -> "GalleryBuilder":
        """Set gallery metadata."""
        self._metadata = GalleryMetadata(
            author=author,
            version=version,
            description=description,
            tags=tags or [],
            license=license,
            category=category,
        )
        return self

    @staticmethod
    def _update_component(
        component: Dict[str, Any],
        label: Optional[str] = None,
        description: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Update component metadata fields."""
        updated = dict(component)
        if label:
            updated["label"] = label
        if description:
            updated["description"] = description
        return updated

    def add_team(
        self,
        team: Dict[str, Any],
        label: Optional[str] = None,
        description: Optional[str] = None,
    ) -> "GalleryBuilder":
        """Add a team component to the gallery."""
        self._teams.append(self._update_component(team, label, description))
        return self

    def add_agent(
        self,
        agent: Dict[str, Any],
        label: Optional[str] = None,
        description: Optional[str] = None,
    ) -> "GalleryBuilder":
        """Add an agent component to the gallery."""
        self._agents.append(self._update_component(agent, label, description))
        return self

    def add_model(
        self,
        model: Dict[str, Any],
        label: Optional[str] = None,
        description: Optional[str] = None,
    ) -> "GalleryBuilder":
        """Add a model client component to the gallery."""
        self._models.append(self._update_component(model, label, description))
        return self

    def add_tool(
        self,
        tool: Dict[str, Any],
        label: Optional[str] = None,
        description: Optional[str] = None,
    ) -> "GalleryBuilder":
        """Add a tool component to the gallery."""
        self._tools.append(self._update_component(tool, label, description))
        return self

    def add_termination(
        self,
        termination: Dict[str, Any],
        label: Optional[str] = None,
        description: Optional[str] = None,
    ) -> "GalleryBuilder":
        """Add a termination condition component to the gallery."""
        self._terminations.append(
            self._update_component(termination, label, description)
        )
        return self

    def add_workbench(
        self,
        workbench: Dict[str, Any],
        label: Optional[str] = None,
        description: Optional[str] = None,
    ) -> "GalleryBuilder":
        """Add a workbench component to the gallery."""
        self._workbenches.append(
            self._update_component(workbench, label, description)
        )
        return self

    def build(self) -> GalleryConfig:
        """Build and return the complete gallery configuration."""
        gallery = GalleryConfig(
            id=self._id,
            name=self._name,
            url=self._url,
            metadata=self._metadata,
            teams=self._teams,
            agents=self._agents,
            models=self._models,
            tools=self._tools,
            terminations=self._terminations,
            workbenches=self._workbenches,
        )
        logger.info(
            "Gallery '%s' built with %d teams, %d agents, %d models, "
            "%d tools, %d terminations, %d workbenches",
            self._name,
            len(self._teams),
            len(self._agents),
            len(self._models),
            len(self._tools),
            len(self._terminations),
            len(self._workbenches),
        )
        return gallery


def _make_openai_model(model_name: str, label: str) -> Dict[str, Any]:
    """Create an OpenAI model component configuration."""
    return {
        "provider": "autogen_ext.models.openai.OpenAIChatCompletionClient",
        "component_type": "model",
        "version": 1,
        "component_version": 1,
        "description": f"Chat completion client for {label}.",
        "label": label,
        "config": {"model": model_name},
    }


def _make_assistant_agent(
    name: str,
    system_message: str,
    description: str,
    model_name: str = "gpt-4o-mini",
    tools: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Create an AssistantAgent component configuration."""
    config: Dict[str, Any] = {
        "name": name,
        "model_client": _make_openai_model(model_name, f"OpenAI {model_name}"),
        "model_context": {
            "provider": "autogen_core.model_context.UnboundedChatCompletionContext",
            "component_type": "chat_completion_context",
            "version": 1,
            "component_version": 1,
            "description": "Unbounded chat completion context.",
            "label": "UnboundedChatCompletionContext",
            "config": {},
        },
        "description": description,
        "system_message": system_message,
        "model_client_stream": False,
        "reflect_on_tool_use": False,
        "tool_call_summary_format": "{result}",
    }
    if tools:
        config["workbench"] = [
            {
                "provider": "autogen_core.tools.StaticStreamWorkbench",
                "component_type": "workbench",
                "version": 1,
                "component_version": 1,
                "description": "Static tool workbench.",
                "label": "StaticStreamWorkbench",
                "config": {"tools": tools},
            }
        ]
    return {
        "provider": "autogen_agentchat.agents.AssistantAgent",
        "component_type": "agent",
        "version": 2,
        "component_version": 2,
        "description": description,
        "label": name,
        "config": config,
    }


def _make_calculator_tool() -> Dict[str, Any]:
    """Create a calculator FunctionTool component."""
    source = (
        'def calculator(a: float, b: float, operator: str) -> str:\n'
        '    try:\n'
        '        if operator == "+":\n'
        '            return str(a + b)\n'
        '        elif operator == "-":\n'
        '            return str(a - b)\n'
        '        elif operator == "*":\n'
        '            return str(a * b)\n'
        '        elif operator == "/":\n'
        '            if b == 0:\n'
        '                return "Error: Division by zero"\n'
        '            return str(a / b)\n'
        '        else:\n'
        '            return "Error: Invalid operator"\n'
        '    except Exception as e:\n'
        '        return f"Error: {str(e)}"\n'
    )
    return {
        "provider": "autogen_core.tools.FunctionTool",
        "component_type": "tool",
        "version": 1,
        "component_version": 1,
        "description": "A calculator for basic arithmetic operations.",
        "label": "Calculator",
        "config": {
            "source_code": source,
            "name": "calculator",
            "description": "A simple calculator that performs basic arithmetic operations",
            "global_imports": [],
            "has_cancellation_support": False,
        },
    }


def _make_termination_condition(
    text: str = "TERMINATE", max_messages: int = 10
) -> Dict[str, Any]:
    """Create a standard OR termination condition (text mention | max messages)."""
    return {
        "provider": "autogen_agentchat.base.OrTerminationCondition",
        "component_type": "termination",
        "version": 1,
        "component_version": 1,
        "label": "OrTerminationCondition",
        "config": {
            "conditions": [
                {
                    "provider": "autogen_agentchat.conditions.TextMentionTermination",
                    "component_type": "termination",
                    "version": 1,
                    "component_version": 1,
                    "description": "Terminate when specific text is mentioned.",
                    "label": "TextMentionTermination",
                    "config": {"text": text},
                },
                {
                    "provider": "autogen_agentchat.conditions.MaxMessageTermination",
                    "component_type": "termination",
                    "version": 1,
                    "component_version": 1,
                    "description": "Terminate after max messages.",
                    "label": "MaxMessageTermination",
                    "config": {
                        "max_messages": max_messages,
                        "include_agent_event": False,
                    },
                },
            ]
        },
    }


def create_default_gallery() -> GalleryConfig:
    """Create a default component gallery with common building blocks.

    Returns a GalleryConfig containing pre-configured models, agents, tools,
    termination conditions, and team templates suitable for getting started
    with AutoGen Studio.

    Returns:
        GalleryConfig: Gallery with default components ready for use.
    """
    calculator_tool = _make_calculator_tool()

    calculator_agent = _make_assistant_agent(
        name="calculator_assistant",
        system_message=(
            "You are a helpful assistant. Use the calculator tool to "
            "perform arithmetic. When done, say TERMINATE."
        ),
        description="An assistant with calculator capabilities.",
        tools=[calculator_tool],
    )

    research_agent = _make_assistant_agent(
        name="research_assistant",
        system_message=(
            "You are a research assistant. Analyze information thoroughly "
            "and provide well-sourced answers. When done, say TERMINATE."
        ),
        description="An agent that performs research and analysis.",
    )

    verifier_agent = _make_assistant_agent(
        name="verifier",
        system_message=(
            "You verify information provided by other agents. Check for "
            "accuracy, completeness, and logical consistency. When satisfied, "
            "say TERMINATE."
        ),
        description="An agent that verifies and validates information.",
    )

    # Team: RoundRobin with calculator
    roundrobin_team = {
        "provider": "autogen_agentchat.teams.RoundRobinGroupChat",
        "component_type": "team",
        "version": 1,
        "component_version": 1,
        "description": "A single AssistantAgent with calculator in RoundRobinGroupChat.",
        "label": "Calculator Team (RoundRobin)",
        "config": {
            "participants": [calculator_agent],
            "termination_condition": _make_termination_condition(),
            "emit_team_events": False,
        },
    }

    # Team: Selector with research + verifier
    selector_team = {
        "provider": "autogen_agentchat.teams.SelectorGroupChat",
        "component_type": "team",
        "version": 1,
        "component_version": 1,
        "description": "Research and verification agents with LLM-driven speaker selection.",
        "label": "Research Team (Selector)",
        "config": {
            "participants": [research_agent, verifier_agent],
            "model_client": _make_openai_model("gpt-4o-mini", "Selector Model"),
            "termination_condition": _make_termination_condition(),
            "emit_team_events": False,
        },
    }

    builder = (
        GalleryBuilder("default-gallery", "Default Gallery")
        .set_metadata(
            author="AutoGen Studio",
            version="1.0.0",
            description="Default component gallery with common building blocks.",
            tags=["default", "starter"],
        )
        .add_model(
            _make_openai_model("gpt-4o-mini", "GPT-4o Mini"),
            label="GPT-4o Mini",
            description="Fast, cost-effective OpenAI model.",
        )
        .add_model(
            _make_openai_model("gpt-4o", "GPT-4o"),
            label="GPT-4o",
            description="Most capable OpenAI model.",
        )
        .add_tool(calculator_tool, label="Calculator", description="Basic arithmetic.")
        .add_agent(
            calculator_agent,
            label="Calculator Assistant",
            description="Agent with calculator tool.",
        )
        .add_agent(
            research_agent,
            label="Research Assistant",
            description="Research and analysis agent.",
        )
        .add_agent(
            verifier_agent,
            label="Verifier",
            description="Information verification agent.",
        )
        .add_termination(
            _make_termination_condition(),
            label="Standard Termination",
            description="TERMINATE text or 10-message limit.",
        )
        .add_team(roundrobin_team, label="Calculator Team")
        .add_team(selector_team, label="Research Team")
    )

    return builder.build()
