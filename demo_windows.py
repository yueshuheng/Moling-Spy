"""Moling Spy - 交互式工作流编排"""
import subprocess
import sys
import time
from pathlib import Path

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)


def make_agent_script(name: str, work_dir: str, launch_cmd: str) -> Path:
    bat_file = LOG_DIR / f"{name}_run.bat"
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        "",
        f"title Moling Spy - {name}",
        f"echo [Moling Spy] Agent: {name}",
        f"echo [Moling Spy] Working Dir: {work_dir}",
        "echo ========================================",
        f"cd /d {work_dir}",
        f"echo Current: %cd%",
        "echo.",
        launch_cmd,
        "echo.",
        "echo ========================================",
        f"echo [Moling Spy] {name} finished.",
        "pause",
    ]
    bat_file.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    return bat_file


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    print("=" * 50)
    print("  Moling Spy - 交互式工作流编排")
    print("=" * 50)

    # Step 1: 在当前终端交互确认
    print()
    project_dir = input("项目目录 [C:\\Git-Dev\\mini-swe-agent]: ").strip()
    if not project_dir:
        project_dir = r"C:\Git-Dev\mini-swe-agent"

    task_desc = input("任务描述 [分析项目结构]: ").strip()
    if not task_desc:
        task_desc = "分析项目结构"

    agent_list = input("使用的 agent (逗号分隔) [claude,codex]: ").strip()
    if not agent_list:
        agent_list = "claude,codex"
    agents = [a.strip() for a in agent_list.split(",") if a.strip()]

    print()
    print("  === 确认 ===")
    print(f"  项目目录: {project_dir}")
    print(f"  任务描述: {task_desc}")
    print(f"  分配 agent: {', '.join(agents)}")
    ok = input("确认? (y/n) [n]: ").strip().lower()
    if ok != "y":
        print("已取消")
        return

    # Step 2: 开窗口
    LAUNCH = {
        "claude": 'echo [Moling] claude -p "%TASK%"',
        "codex": 'echo [Moling] codex exec "%TASK%"',
        "mimo": 'echo [Moling] mimo run "%TASK%"',
    }

    windows = []
    for agent in agents:
        cmd = LAUNCH.get(agent, 'echo [Moling] %AGENT% "%TASK%"').replace("%TASK%", task_desc).replace("%AGENT%", agent)
        print(f"  -> 启动 {agent}")
        bat = make_agent_script(agent, project_dir, cmd)
        proc = subprocess.Popen(["cmd.exe", "/c", str(bat)], creationflags=subprocess.CREATE_NEW_CONSOLE)
        windows.append((agent, proc))

    # Step 3: 监控
    print()
    print("=" * 50)
    print("  窗口已打开！监控中 (Ctrl+C 退出)...")
    print("=" * 50)

    try:
        while True:
            time.sleep(3)
            parts = []
            done = True
            for name, proc in windows:
                ret = proc.poll()
                if ret is None:
                    parts.append(f"{name}:运行中")
                    done = False
                else:
                    parts.append(f"{name}:完成({ret})")
            print(f"  [{time.strftime('%H:%M:%S')}] {' | '.join(parts)}")
            if done:
                print("\n所有 agent 已完成！")
                break
    except KeyboardInterrupt:
        print("\n  (用户中断)")

    print("查看 logs/ 目录下的批处理文件了解详情。")


if __name__ == "__main__":
    main()
