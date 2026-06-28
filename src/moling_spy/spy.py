"""Moling Spy - PTY-based code agent orchestration"""
import os
import re
import time
import json
import select
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from urllib.request import Request, urlopen

from .config import SpyConfig, TaskConfig

# PTY: only available on POSIX (Linux/macOS)
_PTY_AVAILABLE = False
try:
    import pty
    _PTY_AVAILABLE = True
except (ImportError, ModuleNotFoundError):
    pass


# ── Data ─────────────────────────────────────────────────────

@dataclass
class AgentTerminal:
    """A PTY-managed terminal running a coding agent"""

    name: str
    pid: int
    fd: int
    work_dir: str = ""
    status: str = "running"    # running | working | waiting | exited
    buffer: str = ""           # Accumulated output
    last_output: str = ""      # Last line(s) for display
    last_update: float = 0.0
    task: str = ""


# ── PTY Management ──────────────────────────────────────────

def spawn(name: str, work_dir: str, launch_cmd: str) -> AgentTerminal:
    """Fork a PTY running bash, cd to work_dir, execute launch_cmd."""
    if not _PTY_AVAILABLE:
        raise RuntimeError("PTY not available on this platform (requires Linux/macOS)")
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(work_dir)
        os.execvp("bash", ["bash", "--rcfile", "/dev/null"])

    term = AgentTerminal(name=name, pid=pid, fd=fd, work_dir=work_dir, last_update=time.time())
    _write(term, launch_cmd)
    return term


def poll(term: AgentTerminal, timeout: float = 0.05) -> str:
    """Read available output from a PTY. Returns new data or ''."""
    try:
        r, _, _ = select.select([term.fd], [], [], timeout)
        if r:
            data = os.read(term.fd, 4096)
            if data:
                text = data.decode(errors="replace")
                term.buffer += text
                lines = [l for l in text.splitlines() if l.strip()]
                if lines:
                    term.last_output = lines[-1]
                term.last_update = time.time()
                return text
    except (OSError, ValueError):
        term.status = "exited"
    return ""


def check(term: AgentTerminal) -> str:
    """Poll and return status: working | waiting | exited."""
    if term.status == "exited":
        return "exited"
    poll(term)
    try:
        os.kill(term.pid, 0)
    except OSError:
        term.status = "exited"
        return "exited"
    if time.time() - term.last_update > 5:
        term.status = "waiting"
    else:
        term.status = "working"
    return term.status


def send(term: AgentTerminal, text: str) -> None:
    """Send text + newline to the PTY (like user typing Enter)."""
    os.write(term.fd, (text + "\n").encode())


def _write(term: AgentTerminal, text: str) -> None:
    """Write text to PTY without newline."""
    os.write(term.fd, (text + "\n").encode())


def read_output(term: AgentTerminal) -> str:
    """Read and clear accumulated buffer."""
    data = term.buffer
    term.buffer = ""
    return data


# ── Display helpers ─────────────────────────────────────────

def render_status(terms: list[AgentTerminal]) -> str:
    """Format a one-line-per-agent status table for Rich display."""
    lines = []
    for t in terms:
        icon = {"working": "●", "waiting": "○", "exited": "✕", "running": "●"}.get(t.status, "?")
        last = t.last_output[:60] if t.last_output else ""
        lines.append(f"  {icon} {t.name:<12} {t.status:<8} {last}")
    return "\n".join(lines)


# ── Notify ──────────────────────────────────────────────────

def notify_wechat(message: str, webhook_url: str = "") -> str:
    """Send notification via WeChat webhook (企业微信机器人)."""
    if not webhook_url:
        return "WeChat: no webhook_url configured"
    payload = json.dumps({
        "msgtype": "markdown",
        "markdown": {"content": f"## Moling Spy\n{message}"},
    }).encode()
    req = Request(webhook_url, payload, {"Content-Type": "application/json"})
    try:
        urlopen(req, timeout=5)
        return f"WeChat: {message}"
    except Exception as e:
        return f"WeChat failed: {e}"
