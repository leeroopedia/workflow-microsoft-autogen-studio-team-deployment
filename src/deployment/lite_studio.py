"""
Lite Studio - Lightweight deployment wrapper for single-team serving.

LiteStudio provides a minimal deployment path that wraps a single team
configuration into a FastAPI server. It supports running as a blocking
server, a background thread, or a context manager.

Usage:
    from src.deployment.lite_studio import LiteStudio

    # As a blocking server
    studio = LiteStudio(team="config/teams/calculator_team.json", port=8080)
    studio.start()

    # As a context manager
    with LiteStudio(team="config/teams/calculator_team.json") as studio:
        # Server runs in background
        ...
"""

import json
import logging
import os
import subprocess
import tempfile
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional, Union

logger = logging.getLogger(__name__)


class LiteStudio:
    """Lightweight single-team deployment server.

    Wraps a team configuration into a FastAPI application served by uvicorn.
    Supports foreground and background operation, auto browser opening,
    and context manager lifecycle management.

    Example:
        # Foreground (blocking)
        studio = LiteStudio(team="config/teams/my_team.json", port=8080)
        studio.start()

        # Background with context manager
        with LiteStudio(team="config/teams/my_team.json") as studio:
            print(f"Studio running at http://{studio.host}:{studio.port}")
            # Do other work...
    """

    def __init__(
        self,
        team: Optional[Union[str, Path, Dict[str, Any]]] = None,
        host: str = "127.0.0.1",
        port: int = 8080,
        session_name: str = "Lite Session",
        auto_open: bool = True,
    ) -> None:
        """Initialize LiteStudio.

        Args:
            team: Team configuration as file path or dict. If None, uses
                  a default calculator team.
            host: Server bind address.
            port: Server listen port.
            session_name: Display name for the studio session.
            auto_open: Whether to open browser automatically on start.
        """
        self.host = host
        self.port = port
        self.session_name = session_name
        self.auto_open = auto_open
        self._server_thread: Optional[threading.Thread] = None
        self._team_file_path = self._resolve_team(team)

    def _resolve_team(
        self, team: Optional[Union[str, Path, Dict[str, Any]]]
    ) -> str:
        """Resolve team configuration to a file path.

        Handles multiple input formats: file paths, dicts, or None (default).

        Args:
            team: Team configuration in various formats.

        Returns:
            Absolute path to a team configuration JSON file.
        """
        if team is None:
            return self._create_default_team()

        if isinstance(team, (str, Path)):
            path = Path(team)
            if not path.exists():
                raise FileNotFoundError(f"Team file not found: {team}")
            return str(path.absolute())

        if isinstance(team, dict):
            return self._save_to_temp(team)

        raise TypeError(f"Unsupported team type: {type(team)}")

    @staticmethod
    def _create_default_team() -> str:
        """Create a default calculator team configuration.

        Returns:
            Path to a temporary JSON file with the default team.
        """
        default_team = {
            "provider": "autogen_agentchat.teams.RoundRobinGroupChat",
            "component_type": "team",
            "version": 1,
            "component_version": 1,
            "description": "Default team with calculator assistant.",
            "label": "Default Lite Team",
            "config": {
                "participants": [
                    {
                        "provider": "autogen_agentchat.agents.AssistantAgent",
                        "component_type": "agent",
                        "version": 2,
                        "component_version": 2,
                        "description": "An assistant with calculator capabilities.",
                        "label": "Assistant",
                        "config": {
                            "name": "assistant",
                            "model_client": {
                                "provider": "autogen_ext.models.openai.OpenAIChatCompletionClient",
                                "component_type": "model",
                                "version": 1,
                                "component_version": 1,
                                "config": {"model": "gpt-4o-mini"},
                            },
                            "model_context": {
                                "provider": "autogen_core.model_context.UnboundedChatCompletionContext",
                                "component_type": "chat_completion_context",
                                "version": 1,
                                "component_version": 1,
                                "config": {},
                            },
                            "system_message": (
                                "You are a helpful assistant. "
                                "When done, say TERMINATE."
                            ),
                            "model_client_stream": False,
                            "reflect_on_tool_use": False,
                            "tool_call_summary_format": "{result}",
                        },
                    }
                ],
                "termination_condition": {
                    "provider": "autogen_agentchat.base.OrTerminationCondition",
                    "component_type": "termination",
                    "version": 1,
                    "component_version": 1,
                    "config": {
                        "conditions": [
                            {
                                "provider": "autogen_agentchat.conditions.TextMentionTermination",
                                "component_type": "termination",
                                "version": 1,
                                "component_version": 1,
                                "config": {"text": "TERMINATE"},
                            },
                            {
                                "provider": "autogen_agentchat.conditions.MaxMessageTermination",
                                "component_type": "termination",
                                "version": 1,
                                "component_version": 1,
                                "config": {
                                    "max_messages": 10,
                                    "include_agent_event": False,
                                },
                            },
                        ]
                    },
                },
            },
        }
        return LiteStudio._save_to_temp(default_team)

    @staticmethod
    def _save_to_temp(config: Dict[str, Any]) -> str:
        """Save a configuration dict to a temporary JSON file.

        Args:
            config: Configuration dictionary to save.

        Returns:
            Path to the temporary file.
        """
        fd, path = tempfile.mkstemp(suffix=".json", prefix="autogen_team_")
        with os.fdopen(fd, "w") as f:
            json.dump(config, f, indent=2)
        logger.info("Team config written to %s", path)
        return path

    def _setup_environment(self) -> None:
        """Configure environment variables for the lite server."""
        os.environ["AUTOGENSTUDIO_TEAM_FILE"] = self._team_file_path
        os.environ["AUTOGENSTUDIO_SESSION_NAME"] = self.session_name

    def _open_browser(self) -> None:
        """Open the studio URL in the default browser after a short delay."""

        def _delayed_open() -> None:
            time.sleep(3)
            url = f"http://{self.host}:{self.port}"
            logger.info("Opening browser at %s", url)
            webbrowser.open(url)

        thread = threading.Thread(target=_delayed_open, daemon=True)
        thread.start()

    def start(self, background: bool = False) -> None:
        """Start the LiteStudio server.

        Args:
            background: If True, run in a background daemon thread.
                       If False, block until interrupted.
        """
        import uvicorn

        self._setup_environment()

        if self.auto_open:
            self._open_browser()

        logger.info(
            "Starting LiteStudio on %s:%d (team: %s)",
            self.host,
            self.port,
            self._team_file_path,
        )

        if background:
            self._server_thread = threading.Thread(
                target=uvicorn.run,
                kwargs={
                    "app": "autogenstudio.web.app:app",
                    "host": self.host,
                    "port": self.port,
                    "log_level": "info",
                },
                daemon=True,
            )
            self._server_thread.start()
            logger.info("LiteStudio started in background")
        else:
            uvicorn.run(
                "autogenstudio.web.app:app",
                host=self.host,
                port=self.port,
                log_level="info",
            )

    def stop(self) -> None:
        """Stop the background server (best-effort)."""
        logger.info("Stopping LiteStudio")
        self._server_thread = None

    @staticmethod
    def shutdown_port(port: int) -> None:
        """Kill any process listening on the specified port.

        Args:
            port: Port number to free up.
        """
        try:
            result = subprocess.run(
                ["lsof", "-ti", f":{port}"],
                capture_output=True,
                text=True,
                check=False,
            )
            pids = result.stdout.strip().split("\n")
            for pid in pids:
                if pid:
                    subprocess.run(["kill", "-9", pid], check=False)
                    logger.info("Killed process %s on port %d", pid, port)
        except FileNotFoundError:
            logger.warning("lsof not available; cannot auto-kill port %d", port)

    def __enter__(self) -> "LiteStudio":
        """Context manager: start server in background."""
        self.start(background=True)
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Context manager: stop server."""
        self.stop()
