# AutoGen Studio Team Deployment

> Build, test, and deploy multi-agent teams using AutoGen Studio's visual interface and programmatic APIs.

## Overview

### What is this?

This workflow provides an end-to-end process for deploying multi-agent teams with Microsoft AutoGen Studio. It covers every stage from launching the studio, building teams from reusable component galleries, testing them interactively, exporting configurations, and deploying teams as API endpoints or embedded Python services.

### Why use this?

Building multi-agent systems typically requires writing substantial boilerplate code for agent configuration, orchestration, and deployment. AutoGen Studio abstracts this complexity into a visual interface and a component-based configuration system. This workflow codifies the deployment process so teams can be composed, validated, and shipped reliably — whether you prefer a visual drag-and-drop interface or a fully programmatic approach.

### When to use this?

Use this workflow when you need to:

- Rapidly prototype agent team configurations with immediate testing
- Enable non-developers to build agent workflows using pre-built gallery components
- Deploy a tested team configuration as an API endpoint for production use
- Share team configurations across teams via the gallery import/export system
- Manage the full lifecycle of multi-agent deployments

**Example use cases:**
- Customer support team with specialized agents for billing, technical issues, and escalation
- Research team combining a web search agent, analysis agent, and summary writer
- Travel planning team with destination planner, local expert, and language advisor

---

## Quick Start

### Prerequisites

- Python 3.10+
- An OpenAI API key (or compatible LLM provider)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-microsoft-autogen-studio-team-deployment.git
cd workflow-microsoft-autogen-studio-team-deployment
pip install -r requirements.txt
```

### Set your API key

```bash
export OPENAI_API_KEY="your-api-key-here"
```

### Basic Usage

```bash
# Step 1: Build a default component gallery
python scripts/build_gallery.py --output config/gallery/default.json

# Step 2: Compose a team from a template
python scripts/compose_team.py --template calculator --output config/teams/calculator_team.json

# Step 3: Test the team in the playground
python scripts/test_team.py --team config/teams/calculator_team.json --task "What is 25 * 4?"

# Step 4: Validate and export the team
python scripts/export_team.py --validate config/teams/calculator_team.json

# Step 5: Deploy the team
python scripts/deploy_team.py --team config/teams/calculator_team.json --task "What is 100 / 4?"
```

---

## Project Structure

```
workflow-microsoft-autogen-studio-team-deployment/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   ├── teams/                     # Team configuration JSON files
│   │   ├── calculator_team.json   # Single-agent calculator team
│   │   └── travel_team.json       # Multi-agent travel planning team
│   └── gallery/                   # Component gallery configurations
├── src/
│   ├── __init__.py
│   ├── gallery/                   # Step 2: Component gallery builder
│   │   ├── __init__.py
│   │   └── builder.py            # GalleryBuilder fluent API
│   ├── team_builder/              # Step 3: Team composition
│   │   ├── __init__.py
│   │   └── composer.py           # TeamComposer fluent API
│   ├── playground/                # Step 4: Interactive testing
│   │   ├── __init__.py
│   │   └── runner.py             # PlaygroundRunner for test execution
│   ├── export/                    # Step 5: Configuration export
│   │   ├── __init__.py
│   │   └── serializer.py         # TeamExporter with validation
│   └── deployment/                # Step 6: Production deployment
│       ├── __init__.py
│       ├── team_manager.py       # TeamManager for programmatic execution
│       └── lite_studio.py        # LiteStudio lightweight server
├── scripts/                       # Entry points for each workflow step
│   ├── launch_studio.py          # Step 1: Launch AutoGen Studio
│   ├── build_gallery.py          # Step 2: Build component gallery
│   ├── compose_team.py           # Step 3: Compose team from components
│   ├── test_team.py              # Step 4: Test team in playground
│   ├── export_team.py            # Step 5: Export team configuration
│   └── deploy_team.py            # Step 6: Deploy team to production
├── tests/
│   ├── test_gallery_builder.py   # Gallery builder tests
│   ├── test_team_composer.py     # Team composer tests
│   └── test_exporter.py          # Exporter and validator tests
└── examples/                      # Example configurations
```

**Why this structure?** The repository mirrors the six-step deployment workflow. Each `src/` subdirectory maps to a workflow step, and each `scripts/` entry point provides a CLI for that step. The `config/` directory holds the declarative team and gallery configurations that flow through the pipeline. This makes it easy to follow the workflow sequentially or jump to any individual step.

---

## Configuration

Team configurations use AutoGen's `ComponentModel` JSON format — a declarative schema that captures the full team specification including agents, model clients, tools, termination conditions, and orchestration settings.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `provider` | Fully-qualified class path for the component | Required |
| `component_type` | Type: `team`, `agent`, `model`, `tool`, `termination` | Required |
| `config.participants` | List of agent components in the team | Required |
| `config.termination_condition` | When to stop the team execution | Optional |
| `config.model_client` | LLM for speaker selection (SelectorGroupChat) | Optional |
| `config.max_turns` | Maximum execution turns | Optional |

### Team Types

| Type | Provider | Description |
|------|----------|-------------|
| RoundRobin | `autogen_agentchat.teams.RoundRobinGroupChat` | Agents take turns sequentially |
| Selector | `autogen_agentchat.teams.SelectorGroupChat` | LLM picks the next speaker |
| Swarm | `autogen_agentchat.teams.Swarm` | Agents hand off dynamically |

---

## Detailed Usage

### Step-by-Step Guide

#### Step 1: Launch AutoGen Studio

Start the full web UI or lightweight single-team mode:

```bash
# Full UI mode
python scripts/launch_studio.py --mode ui --port 8081

# Lite mode with a specific team
python scripts/launch_studio.py --mode lite --team config/teams/calculator_team.json --port 8080
```

#### Step 2: Build a Component Gallery

Create a gallery of reusable components (models, agents, tools, teams):

```bash
python scripts/build_gallery.py \
    --output config/gallery/my_gallery.json \
    --name "My Organization Gallery" \
    --author "Team Name"
```

Or build programmatically:

```python
from src.gallery.builder import GalleryBuilder

gallery = (
    GalleryBuilder("my-gallery", "My Gallery")
    .set_metadata(author="team", version="1.0.0")
    .add_model(model_config, label="GPT-4o Mini")
    .add_agent(agent_config, label="Research Agent")
    .add_team(team_config, label="Research Team")
    .build()
)
gallery.save("config/gallery/custom.json")
```

#### Step 3: Compose a Team

Build teams from templates or compose programmatically:

```bash
# From template
python scripts/compose_team.py --template travel --output config/teams/travel_team.json

# List available templates
python scripts/compose_team.py --list-templates
```

Programmatic composition:

```python
from src.team_builder.composer import TeamComposer

team = (
    TeamComposer()
    .set_team_type("RoundRobinGroupChat")
    .set_label("My Team")
    .add_participant(agent_config)
    .set_termination(termination_config)
    .compose()
)
```

#### Step 4: Test in the Playground

Run the team against a task and observe streaming output:

```bash
python scripts/test_team.py \
    --team config/teams/travel_team.json \
    --task "Plan a 3-day trip to Tokyo" \
    --stats
```

#### Step 5: Export the Configuration

Validate and export for deployment:

```bash
# Validate only
python scripts/export_team.py --validate config/teams/travel_team.json

# Export with validation
python scripts/export_team.py \
    --source config/teams/travel_team.json \
    --destination exports/travel_team_v1.json
```

#### Step 6: Deploy the Team

Multiple deployment options:

```bash
# Single task execution
python scripts/deploy_team.py \
    --team config/teams/calculator_team.json \
    --task "What is 15 * 7?"

# Serve as HTTP endpoint via LiteStudio
python scripts/deploy_team.py \
    --team config/teams/calculator_team.json \
    --serve --port 8080

# Batch execution from a tasks file
python scripts/deploy_team.py \
    --team config/teams/calculator_team.json \
    --tasks-file tasks.txt
```

### Advanced Options

All scripts support `--help` for full argument documentation:

```bash
python scripts/deploy_team.py --help
```

**Environment variables:**

| Variable | Description |
|----------|-------------|
| `OPENAI_API_KEY` | OpenAI API key for model access |
| `AUTOGENSTUDIO_TEAM_FILE` | Team config path (used by LiteStudio) |
| `AUTOGENSTUDIO_SESSION_NAME` | Session display name |

---

## Development

### Running Tests

```bash
pytest tests/ -v
```

### Code Style

This project follows standard Python conventions with type hints on all function signatures.

---

## References

- [AutoGen Repository](https://github.com/microsoft/autogen) — Source framework
- [AutoGen Studio User Guide](https://microsoft.github.io/autogen/stable/user-guide/autogenstudio-user-guide/) — Official documentation
- [AutoGen AgentChat Documentation](https://microsoft.github.io/autogen/stable/user-guide/agentchat-user-guide/) — Agent and team APIs

---

## License

MIT
