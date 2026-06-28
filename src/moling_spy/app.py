"""Moling Spy CLI — orchestrate coding agents via PTY terminals."""
import os
import threading

import typer
from dotenv import load_dotenv
from rich.columns import Columns
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich import box
from langchain_core.messages import HumanMessage, AIMessage

from .agent import create_moling_spy, _agents
from .spy import poll, check

app = typer.Typer(help="Moling Spy (墨灵特工) — Coding Agent Orchestrator")
console = Console()


def _start_poller():
    """Daemon thread to poll PTY output for all agents every 1s."""
    stop = threading.Event()

    def _loop():
        while not stop.is_set():
            for t in list(_agents.values()):
                try:
                    poll(t)
                    check(t)
                except Exception:
                    pass
            threading.Event().wait(1)

    threading.Thread(target=_loop, daemon=True).start()
    return stop


def _render(messages: list):
    """Clear screen and re-draw conversation + agent panels."""
    console.clear()

    # ── Chat ─────────────────────────────────────────
    chat = []
    for m in messages:
        if isinstance(m, HumanMessage):
            chat.append(f"[cyan]You:[/] {m.content[:200]}")
        elif isinstance(m, AIMessage) and m.content:
            chat.append(f"[green]Spy:[/] {m.content[:200]}")

    console.print(Panel(
        "\n".join(chat[-10:]) or "[dim]Start by describing your task.[/dim]",
        title="[bold]Conversation",
        box=box.ROUNDED,
    ))

    # ── Agent panels ─────────────────────────────────
    if not _agents:
        console.print(Panel(
            "[dim]No agents running yet.[/dim]",
            title="[bold]Agents",
            box=box.ROUNDED,
        ))
        return

    panels = []
    for name, term in _agents.items():
        out = term.buffer[-400:] if term.buffer else ""
        style = {"working": "green", "waiting": "yellow", "exited": "red"}.get(
            term.status, "white"
        )
        panels.append(Panel(
            Text(out, style=style) if out else Text(f"({term.status})", style=style),
            title=f"[bold]{name} [{term.status.upper()}]",
            border_style=style,
            box=box.ROUNDED,
        ))
    console.print(Columns(panels, equal=True, expand=True))


@app.command()
def run(
    model: str = typer.Option(
        "claude-sonnet-4-20250514",
        "--model", "-m",
        help="Anthropic model name",
    ),
    mode: str = typer.Option(
        "monitor",
        "--mode",
        help="monitor | managed",
    ),
):
    """Start the Moling Spy interactive session."""
    load_dotenv()

    if not os.environ.get("ANTHROPIC_API_KEY"):
        console.print("[red]Error:[/] ANTHROPIC_API_KEY not set")
        raise typer.Exit(1)

    with console.status("[bold]Initializing Moling Spy..."):
        spy = create_moling_spy(model)

    console.print(Panel.fit(
        f"[bold]Moling Spy (墨灵特工)[/]  ✅  {model}  |  {mode}",
        box=box.DOUBLE, padding=(1, 2),
    ))

    stop = _start_poller()
    messages: list = []

    try:
        while True:
            _render(messages)
            user = console.input("\n[cyan]You:> [/]").strip()

            if not user:
                continue
            if user.lower() in ("exit", "quit", "q"):
                break

            with console.status("[bold green]Moling Spy orchestrating..."):
                try:
                    result = spy.invoke({
                        "messages": messages + [HumanMessage(content=user)]
                    })
                    messages = result["messages"]
                except Exception as e:
                    console.print(f"[red]Error:[/] {e}")

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted.[/yellow]")
    finally:
        stop.set()
        console.print("[dim]Moling Spy shut down.[/dim]")
