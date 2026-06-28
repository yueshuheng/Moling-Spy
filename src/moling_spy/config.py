"""Configuration dataclasses for Moling Spy"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class AgentConfig:
    """Configuration for a single CLI coding agent"""

    name: str
    display_name: str = ""
    work_dir: str = "."
    launch_template: str = "echo {task}"
    env: dict[str, str] = field(default_factory=dict)
    timeout: int = 600


@dataclass
class TaskConfig:
    """A task to be executed by one or more agents"""

    description: str
    agents: list[str] = field(default_factory=list)
    work_dir: str = ""


@dataclass
class SpyConfig:
    """Global spy configuration"""

    mode: str = "monitor"                      # "monitor" | "managed"
    global_timeout: int = 600
    webhook_url: Optional[str] = None
    log_dir: Path = Path("logs")
    poll_interval: float = 3.0

    agents: dict[str, AgentConfig] = field(default_factory=lambda: {
        "claude": AgentConfig(
            name="claude",
            display_name="Claude Code",
            launch_template='claude -p "{task}"',
        ),
        "codex": AgentConfig(
            name="codex",
            display_name="Codex CLI",
            launch_template='codex exec "{task}"',
        ),
        "mimo": AgentConfig(
            name="mimo",
            display_name="MiMo Code",
            launch_template='npx @mimo-ai/cli run "{task}"',
        ),
    })
