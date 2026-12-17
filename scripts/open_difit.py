"""在本地浏览器打开 difit 审阅页。"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
import time
from typing import Callable, Optional

from review_node import resolve_node


PACKAGE = Path(__file__).resolve().parents[1] / "assets" / "difit"
ENTRY = PACKAGE / "node_modules" / "difit" / "dist" / "cli" / "index.js"

# 启动后的短暂存活探测窗口与轮询步长（秒），用于尽早暴露配置或端口启动错误。
STARTUP_CHECK_SECONDS = 0.4
POLL_INTERVAL_SECONDS = 0.05


def resolve_executable() -> str:
    """
    检查 difit 安装及运行环境，返回启动用的 Node.js 路径。
    """
    if not ENTRY.is_file():
        raise FileNotFoundError(f'Install difit with npm ci --ignore-scripts --prefix "{PACKAGE}".')
    return resolve_node((22, 12))


def terminate_process(process: subprocess.Popen) -> None:
    """
    安全终止仍在运行的 difit 子进程，避免残留本地监听端口并兼容退出竞态。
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


def open_comparison(
    node: str,
    patch: bytes,
    *,
    wait: bool = False,
    on_launched: Optional[Callable[[dict], None]] = None,
) -> dict:
    """
    将补丁交给 difit，在本机打开浏览器并返回启动状态与进程 ID。

    wait 为真时在前台阻塞等待 difit 退出（通过 on_launched 提前输出就绪信息），
    适用于命令结束即回收子进程树的受限宿主。
    """
    # 使用临时文件传递补丁和收集启动期错误，避免非等待模式下关闭 PIPE 导致子进程断管退出。
    with tempfile.TemporaryFile() as patch_file, tempfile.TemporaryFile() as error_file:
        patch_file.write(patch)
        patch_file.seek(0)
        process = subprocess.Popen(
            [node, str(ENTRY), "--host", "127.0.0.1", "-"],
            stdin=patch_file,
            stdout=subprocess.DEVNULL,
            stderr=error_file,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            start_new_session=(os.name != "nt" and not wait),
        )

        # 在短暂窗口内检查子进程是否启动即崩溃，避免假阳性返回 launched。
        deadline = time.monotonic() + STARTUP_CHECK_SECONDS
        return_code = process.poll()
        while return_code is None and time.monotonic() < deadline:
            time.sleep(POLL_INTERVAL_SECONDS)
            return_code = process.poll()

        if return_code is not None and return_code != 0:
            error_file.seek(0)
            message = error_file.read().decode("utf-8", errors="replace").strip()
            raise ValueError(message or f"difit exited immediately ({return_code}).")

    result: dict = {"status": "launched", "pid": process.pid}
    if wait:
        result["waiting"] = True
    if on_launched is not None:
        on_launched(result)

    # 等待模式下保持当前进程存活直至审阅结束，中断时主动清理子进程。
    if wait:
        try:
            process.wait()
        finally:
            terminate_process(process)

    return result
