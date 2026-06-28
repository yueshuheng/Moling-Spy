"""Moling Spy Agent - LangChain agent driving PTY tools"""
import os
import json
import time
from typing import Optional

from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langchain.agents.factory import create_agent

from .spy import (
    AgentTerminal,
    spawn, poll, check, send, read_output,
    render_status, notify_wechat,
)

_agents: dict[str, AgentTerminal] = {}
"""Global registry of spawned agent terminals."""


# ── Tools ──────────────────────────────────────────────────


@tool
def bash(command: str) -> str:
    """Execute a shell command and return the output. Use to explore projects, check directories, find files."""
    import subprocess
    result = subprocess.run(command, shell=True, capture_output=True, text=True, timeout=30)
    output = result.stdout + result.stderr
    return output[:2000] or "(no output)"


@tool
def check_agents() -> str:
    """Check the status of all running coding agents. Returns a table of name/status/last_output."""
    if not _agents:
        return "No agents running."
    results = []
    for name, term in list(_agents.items()):
        status = check(term)
        last = (term.last_output or "")[:80]
        elapsed = int(time.time() - term.last_update)
        results.append(f"  [{status:8}] {name:12} {last} ({elapsed}s idle)")
    return "\n".join(results)


@tool
def open_agent(name: str, task: str, work_dir: str = ".") -> str:
    """Launch a coding agent in a new PTY terminal. name: claude/codex/mimo or custom. task: the prompt for the agent."""
    from .config import SpyConfig
    cfg = SpyConfig()
    agent_cfg = cfg.agents.get(name)
    if not agent_cfg:
        return f"Unknown agent: {name}. Available: {list(cfg.agents.keys())}"
    launch_cmd = agent_cfg.launch_template.format(task=task)
    term = spawn(name, work_dir, launch_cmd)
    _agents[name] = term
    return f"Launched {name} (pid={term.pid}) with task: {task}"


@tool
def send_input(agent_name: str, text: str) -> str:
    """Send text input to a coding agent that is waiting for user input (e.g. answer 'y/n')."""
    term = _agents.get(agent_name)
    if not term:
        return f"Agent '{agent_name}' not found."
    if term.status == "exited":
        return f"Agent '{agent_name}' already exited."
    send(term, text)
    return f"Sent '{text}' to {agent_name}"


@tool
def read_agent_output(agent_name: str) -> str:
    """Read the full accumulated output from a coding agent. Use to see what the agent produced."""
    term = _agents.get(agent_name)
    if not term:
        return f"Agent '{agent_name}' not found."
    output = read_output(term)
    return output[-3000:] if output else "(no output yet)"


@tool
def notify_wechat_tool(message: str) -> str:
    """Send a notification to the user via terminal and WeChat (if configured)."""
    from .config import SpyConfig
    cfg = SpyConfig()
    terminal_msg = f"\n  [Moling Spy] {message}"
    if cfg.webhook_url:
        notify_wechat(message, cfg.webhook_url)
    return terminal_msg


# ── System Prompt ──────────────────────────────────────────

SYSTEM_PROMPT = """You are Moling Spy (墨灵特工), a coding agent orchestrator.

You control multiple coding agents that run in separate PTY terminals. Your job is to coordinate them.

## Your tools

- **bash**: Execute shell commands (explore project, check files, etc.)
- **open_agent**: Launch a coding agent in a new PTY terminal
- **check_agents**: Check status of all running agents (working/waiting/exited)
- **send_input**: Send text input to a waiting agent (answer prompts)
- **read_agent_output**: Read an agent's full output
- **notify_wechat_tool**: Send notification to user

## Workflow

1. User gives a task → use bash to explore the project
2. Launch coding agents with open_agent
3. Monitor with check_agents. When an agent is "waiting", tell the user
4. If user tells you what to reply, use send_input
5. When all done, notify the user"""


# ── Agent Factory ──────────────────────────────────────────

def create_moling_spy(model_name: str = "claude-sonnet-4-20250514") -> "CompiledStateGraph":
    """Create and return a Moling Spy LangChain agent (CompiledStateGraph)."""
    tools = [bash, check_agents, open_agent, send_input, read_agent_output, notify_wechat_tool]
    model = init_chat_model(f"anthropic:{model_name}", temperature=0)
    agent = create_agent(model, tools, system_prompt=SYSTEM_PROMPT)
    return agent
