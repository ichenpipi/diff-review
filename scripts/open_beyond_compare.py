"""将一对本地文件或目录交给 Beyond Compare 审阅。"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
from typing import Callable, Optional


# 非等待模式下的短启动与单实例 IPC 转交探测窗口（秒）。
HANDOFF_CHECK_SECONDS = 0.8

# 等待模式下的快速启动检查窗口（秒）。
WAIT_STARTUP_CHECK_SECONDS = 0.2

# 轮询子进程存活状态的步长（秒）。
POLL_INTERVAL_SECONDS = 0.05


def resolve_executable(explicit_path: Path | None) -> str:
    """
    返回 Beyond Compare 的可执行路径。显式路径优先。
    """
    if explicit_path is not None:
        resolved = explicit_path.expanduser().resolve(strict=True)
        if not resolved.is_file():
            raise ValueError(f"Not an executable file: {resolved}")
        return str(resolved)

    executable_name = "BCompare.exe" if os.name == "nt" else "bcompare"
    executable = shutil.which(executable_name)
    if executable:
        return executable

    if os.name == "nt":
        install_roots = [
            Path(os.environ[name])
            for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)")
            if os.environ.get(name)
        ]
        local_app_data = os.environ.get("LOCALAPPDATA")
        if local_app_data:
            install_roots.append(Path(local_app_data) / "Programs")

        for version in (5, 4):
            for root in install_roots:
                candidate = root / f"Beyond Compare {version}" / executable_name
                if candidate.is_file():
                    return str(candidate)

    raise FileNotFoundError(
        "Beyond Compare was not found. Pass its executable path with --executable."
    )


def open_comparison(
    executable: str,
    before: Path,
    proposed: Path,
    title: str = "",
    *,
    solo: bool = False,
) -> subprocess.Popen:
    """
    打开左右快照并返回启动进程。非空标题显示在对比窗口，左右仍标为 Before 和 After。

    solo 为真时附加独立实例标志（Windows 为 /solo，POSIX 为 -solo），确保启动新窗口。
    """
    option_prefix = "/" if os.name == "nt" else "-"
    command = [executable]
    if solo:
        command.append(f"{option_prefix}solo")
    if before.is_dir():
        command.append(f"{option_prefix}expandall")
    if title:
        # Windows 版会把转义直双引号的反斜杠显示出来，用全角引号保留可见标点。
        if os.name == "nt":
            title = title.replace('"', "＂")
        command.extend((f"{option_prefix}title1={title} - Before", f"{option_prefix}title2=After"))
    command.extend((str(before), str(proposed)))
    return subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def terminate_process(process: subprocess.Popen) -> None:
    """
    安全终止仍在运行的独立 Beyond Compare 子进程，并兼容进程刚退出时的竞态错误。
    """
    if process.poll() is not None:
        return
    try:
        process.terminate()
    except OSError:
        if process.poll() is not None:
            return
        raise
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            process.kill()
        except OSError:
            if process.poll() is not None:
                return
            raise
        process.wait()


def launch_comparison(
    executable: str,
    before: Path,
    proposed: Path,
    title: str = "",
    *,
    wait: bool = False,
    on_launched: Optional[Callable[[dict], None]] = None,
) -> dict:
    """
    启动 Beyond Compare 审阅会话，执行启动与转交检查并按需前台阻塞等待关闭。

    wait 为真时自动启用独立实例模式以绑定窗口生命周期，并通过 on_launched 提前输出就绪结果。
    """
    process = open_comparison(executable, before, proposed, title, solo=wait)

    # 非等待模式留出短暂窗口完成单实例 IPC 转交，同时第一时间暴露启动失败。
    check_seconds = WAIT_STARTUP_CHECK_SECONDS if wait else HANDOFF_CHECK_SECONDS
    deadline = time.monotonic() + check_seconds
    return_code = process.poll()
    while return_code is None and time.monotonic() < deadline:
        time.sleep(POLL_INTERVAL_SECONDS)
        return_code = process.poll()

    if return_code is not None and return_code != 0:
        raise ValueError(f"Beyond Compare exited immediately ({return_code}).")

    result: dict = {"status": "launched", "pid": process.pid}
    if wait:
        result["waiting"] = True
    if on_launched is not None:
        on_launched(result)

    # 等待模式下保持当前进程阻塞直至窗口关闭，中断时主动清理独立子进程。
    if wait:
        try:
            process.wait()
        finally:
            terminate_process(process)

    return result


def main() -> None:
    """
    启动指定的对比会话，输出用于核验的左右路径和启动进程 ID。
    """
    parser = argparse.ArgumentParser(description="Open two local files or directories in Beyond Compare.")
    parser.add_argument("before", type=Path, help="Baseline file or directory on the left")
    parser.add_argument("proposed", type=Path, metavar="after", help="File or directory on the right")
    parser.add_argument("--executable", type=Path, help="Path to the Beyond Compare executable")
    parser.add_argument("--title", default="", help="Review title displayed in the comparison window")
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Open a standalone window and wait in the foreground until it closes",
    )
    args = parser.parse_args()

    emitted = False

    def emit_payload(payload: dict) -> None:
        """
        输出单行 JSON 审阅结果并立即刷新标准输出。
        """
        nonlocal emitted
        if emitted:
            return
        print(json.dumps({"before": str(before), "proposed": str(proposed), **payload}), flush=True)
        emitted = True

    previous_sigterm = None
    if args.wait and hasattr(signal, "SIGTERM"):
        def handle_sigterm(signum: int, _frame: object) -> None:
            """收到 SIGTERM 时触发 SystemExit 以执行清理逻辑。"""
            raise SystemExit(128 + signum)

        previous_sigterm = signal.signal(signal.SIGTERM, handle_sigterm)

    try:
        # 验证左右路径配对，再定位查看器。
        before = args.before.expanduser().resolve(strict=True)
        proposed = args.proposed.expanduser().resolve(strict=True)
        comparing_folders = before.is_dir() and proposed.is_dir()
        comparing_files = before.is_file() and proposed.is_file()
        if before == proposed:
            raise ValueError("Before and After must be different paths.")
        if not (comparing_folders or comparing_files):
            raise ValueError("Supply either two files or two directories.")
        title = " ".join(args.title.split())
        executable = resolve_executable(args.executable)
        result = launch_comparison(
            executable,
            before,
            proposed,
            title,
            wait=args.wait,
            on_launched=emit_payload if args.wait else None,
        )
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    finally:
        if previous_sigterm is not None:
            signal.signal(signal.SIGTERM, previous_sigterm)

    if not emitted:
        emit_payload(result)


if __name__ == "__main__":
    main()
