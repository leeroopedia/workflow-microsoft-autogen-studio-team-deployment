#!/usr/bin/env python3
"""
Compose Team - Build a team configuration from components.

This script corresponds to Step 3 of the Studio Team Deployment workflow.
It programmatically composes a multi-agent team, mirroring the visual
team builder in AutoGen Studio.

Usage:
    # Create a travel planning team
    python scripts/compose_team.py --template travel --output config/teams/travel_team.json

    # Create a calculator team
    python scripts/compose_team.py --template calculator --output config/teams/calculator_team.json

    # Show help
    python scripts/compose_team.py --help
"""

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.team_builder.composer import TeamComposer
from src.gallery.builder import (
    _make_assistant_agent,
    _make_calculator_tool,
    _make_openai_model,
    _make_termination_condition,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def build_calculator_team() -> dict:
    """Build a single-agent calculator team."""
    calculator_tool = _make_calculator_tool()
    agent = _make_assistant_agent(
        name="calculator_assistant",
        system_message=(
            "You are a helpful assistant. Use the calculator tool to "
            "perform arithmetic. When done, say TERMINATE."
        ),
        description="An assistant with calculator capabilities.",
        tools=[calculator_tool],
    )
    termination = _make_termination_condition()

    return (
        TeamComposer()
        .set_team_type("RoundRobinGroupChat")
        .set_label("Calculator Team")
        .set_description("A single assistant with calculator in RoundRobinGroupChat.")
        .add_participant(agent)
        .set_termination(termination)
        .compose()
    )


def build_travel_team() -> dict:
    """Build a multi-agent travel planning team."""
    planner = _make_assistant_agent(
        name="planner_agent",
        system_message=(
            "You are a helpful assistant that can suggest a travel plan "
            "for a user based on their request."
        ),
        description="A helpful assistant that can plan trips.",
        model_name="gpt-4o-mini",
    )
    local = _make_assistant_agent(
        name="local_agent",
        system_message=(
            "You are a helpful assistant that can suggest authentic and "
            "interesting local activities or places to visit for a user "
            "and can utilize any context information provided."
        ),
        description="A local expert that suggests activities and places.",
        model_name="gpt-4o-mini",
    )
    language = _make_assistant_agent(
        name="language_agent",
        system_message=(
            "You are a helpful assistant that can review travel plans, "
            "providing feedback on important tips about how best to "
            "address language or communication challenges for the destination."
        ),
        description="A language and communication advisor.",
        model_name="gpt-4o-mini",
    )
    summarizer = _make_assistant_agent(
        name="travel_summary_agent",
        system_message=(
            "You are a helpful assistant that takes all suggestions and "
            "advice from the other agents and provides a detailed final "
            "travel plan. Ensure the final plan is integrated and complete. "
            "When the plan is complete, respond with TERMINATE."
        ),
        description="A summarizer that creates the final travel plan.",
        model_name="gpt-4o-mini",
    )
    termination = _make_termination_condition()

    return (
        TeamComposer()
        .set_team_type("RoundRobinGroupChat")
        .set_label("Travel Planning Team")
        .set_description(
            "A multi-agent team for collaborative travel planning with "
            "specialized planner, local expert, language advisor, and summarizer."
        )
        .add_participant(planner)
        .add_participant(local)
        .add_participant(language)
        .add_participant(summarizer)
        .set_termination(termination)
        .compose()
    )


def build_research_team() -> dict:
    """Build a research team with selector-based orchestration."""
    researcher = _make_assistant_agent(
        name="researcher",
        system_message=(
            "You are a research assistant. Analyze information thoroughly "
            "and provide well-sourced answers."
        ),
        description="An agent that performs research and analysis.",
        model_name="gpt-4o-mini",
    )
    verifier = _make_assistant_agent(
        name="verifier",
        system_message=(
            "You verify information provided by other agents. Check for "
            "accuracy, completeness, and logical consistency. When "
            "satisfied, say TERMINATE."
        ),
        description="An agent that verifies and validates information.",
        model_name="gpt-4o-mini",
    )
    termination = _make_termination_condition()
    model_client = _make_openai_model("gpt-4o-mini", "Selector Model")

    return (
        TeamComposer()
        .set_team_type("SelectorGroupChat")
        .set_label("Research Team")
        .set_description(
            "A research team with LLM-driven speaker selection for "
            "collaborative research and verification."
        )
        .add_participant(researcher)
        .add_participant(verifier)
        .set_termination(termination)
        .set_model_client(model_client)
        .compose()
    )


TEMPLATES = {
    "calculator": build_calculator_team,
    "travel": build_travel_team,
    "research": build_research_team,
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--template",
        choices=list(TEMPLATES.keys()),
        default="calculator",
        help=f"Team template to use (default: calculator). Options: {list(TEMPLATES.keys())}",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output path for team JSON (default: config/teams/<template>_team.json)",
    )
    parser.add_argument(
        "--list-templates",
        action="store_true",
        help="List available team templates",
    )

    args = parser.parse_args()

    if args.list_templates:
        print("Available team templates:")
        for name, builder in TEMPLATES.items():
            print(f"  {name}: {builder.__doc__.strip()}")
        return

    output = args.output or f"config/teams/{args.template}_team.json"

    logger.info("Building team from template: %s", args.template)
    team_config = TEMPLATES[args.template]()

    output_path = Path(output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(team_config, f, indent=2)

    logger.info("Team configuration saved to %s", output)
    participants = team_config["config"].get("participants", [])
    logger.info(
        "  Type: %s, Participants: %d",
        team_config["config"].get("participants", [{}])[0].get("provider", "unknown").split(".")[-1]
        if participants
        else "none",
        len(participants),
    )


if __name__ == "__main__":
    main()
