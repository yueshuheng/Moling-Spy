"""Show a static mockup of the Rich Layout (works on any platform)"""
from rich.layout import Layout
from rich.panel import Panel
from rich.console import Console
from rich.text import Text
from rich import box

layout = Layout()
layout.split_column(
    Layout(name="chat", size=5),
    Layout(name="agents", size=12),
)
layout["agents"].split_row(
    Layout(name="claude"),
    Layout(name="codex"),
    Layout(name="mimo"),
)

layout["chat"].update(Panel(
    Text("> claude 和 codex 重构 auth 模块\n> mimo 做 code review\n> 已启动 3 个 agent"),
    title="[bold]Moling Spy", box=box.ROUNDED,
))

layout["claude"].update(Panel(
    Text("Analyzing auth.go...\nFound JWT token implementation\nRefactoring validation logic...\n? Proceed with refactor? [y/n]:\n\n○ WAITING", style="yellow"),
    title="[bold]Claude Code", border_style="yellow", box=box.ROUNDED,
))

layout["codex"].update(Panel(
    Text("Identifying test targets...\nGenerating test_auth.py...\nRunning tests...\nAll 12 tests passing!\n\n✓ COMPLETED", style="dim"),
    title="[bold]Codex CLI", border_style="dim", box=box.ROUNDED,
))

layout["mimo"].update(Panel(
    Text("Linting codebase...\nChecking style conventions...\nFound 3 style issues\nGenerating report...\n\n▶ WORKING", style="green"),
    title="[bold]MiMo Code", border_style="green", box=box.ROUNDED,
))

console = Console(width=100)
console.print(layout)
