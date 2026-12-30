"""用 Pierre Diffs 生成离线审阅报告。"""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from typing import Sequence
import webbrowser

from review_node import resolve_node
import review_output
from review_patch import EolChange


PACKAGE = Path(__file__).resolve().parents[1] / "assets" / "pierre-diffs"

# Windows 下触发默认浏览器后等待短暂交接窗口，降低命令退出回收子进程时中断 URL 转交的概率（秒）。
BROWSER_HANDOFF_SECONDS = 0.8


def resolve_executable() -> str:
    """
    检查 Pierre Diffs 安装及运行环境，返回渲染用的 Node.js 路径。
    """
    dependencies = ("@pierre/diffs", "@pierre/theming", "@pierre/trees", "esbuild")
    if any(not (PACKAGE / "node_modules" / name / "package.json").is_file() for name in dependencies):
        raise FileNotFoundError(f'Install Pierre Diffs with npm ci --ignore-scripts --prefix "{PACKAGE}".')
    return resolve_node((22, 0))


def open_comparison(
    node: str,
    patch: bytes,
    language: str = "en",
    title: str = "",
    *,
    original_path: Path | None = None,
    directory: bool = False,
    full_patch: bytes | None = None,
    limit_full_files: bool = False,
    open_browser: bool = True,
    output_path: Path | None = None,
    overwrite: bool = False,
    eol_changes: Sequence[EolChange] = (),
    alternate_patch: bytes | None = None,
    initial_ignore_eol: bool = True,
) -> dict:
    """
    生成离线报告并按需在默认浏览器中打开，返回状态与报告路径。

    original_path 是原项目位置；full_patch 提供可选的完整上下文；
    limit_full_files 为真时按报告字节数选择要嵌入的文件；
    open_browser 为假时仅生成报告不启动浏览器；output_path 指定报告写入目标，overwrite 为真时允许原子替换已有普通文件；
    eol_changes 与 alternate_patch 提供行尾徽标及前端行尾差异切换数据。
    """

    # 新增、删除或改名的目标在项目中可能暂时不存在。绝对化时保留项目里的符号链接路径。
    source_location = None
    if original_path is not None:
        original = Path(os.path.abspath(original_path.expanduser()))
        if original.exists() and original.is_dir() != directory:
            raise ValueError("--original-path must match the file or directory type of the snapshots.")
        source_location = {
            "path": os.path.join(original, "") if directory else str(original),
            "separator": os.sep if directory else None,
        }

    command = [node, str(PACKAGE / "render-pierre.mjs"), language, title, json.dumps(source_location)]
    render_input = patch
    needs_json_input = full_patch is not None or bool(eol_changes) or alternate_patch is not None
    if needs_json_input:
        payload: dict = {"patch": patch.decode("utf-8", errors="replace")}
        if full_patch is not None:
            command.append("--auto-full-files" if limit_full_files else "--full-files")
            payload["fullPatch"] = full_patch.decode("utf-8", errors="replace")
        else:
            command.append("--json-input")
        if eol_changes:
            payload["eolChanges"] = [
                {
                    "path": change.path,
                    "prevPath": change.prev_path,
                    "before": change.before,
                    "after": change.after,
                    "eolOnly": change.eol_only,
                }
                for change in eol_changes
            ]
            payload["initialIgnoreEol"] = initial_ignore_eol
        if alternate_patch is not None:
            payload["altPatch"] = alternate_patch.decode("utf-8", errors="replace")
        render_input = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    # 在写文件前确认渲染成功，避免留下不完整报告。
    result = subprocess.run(
        command,
        input=render_input,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(message or f"Pierre Diffs could not render the patch ({result.returncode}).")

    # 浏览器关闭后报告仍可重新打开，因此保留文件并返回其位置；写入失败时清理残留文件。
    if output_path is not None:
        path = review_output.write_output_file(output_path, result.stdout, overwrite=overwrite)
    else:
        report = tempfile.NamedTemporaryFile(prefix="diff-review-", suffix=".html", delete=False)
        path = Path(report.name)
        try:
            with report:
                report.write(result.stdout)
        except OSError:
            path.unlink(missing_ok=True)
            raise

    # 显式跳过浏览器启动时直接返回已生成的离线报告路径。
    if not open_browser:
        return {"status": "generated", "report": str(path)}

    # 请求默认浏览器打开报告，在 Windows 下短暂等待以完成向常驻浏览器的 URL 交接。
    try:
        opened = webbrowser.open(path.as_uri())
    except (webbrowser.Error, OSError, ValueError):
        opened = False
    if opened and os.name == "nt":
        time.sleep(BROWSER_HANDOFF_SECONDS)
    return {"status": "launched" if opened else "generated", "report": str(path)}
