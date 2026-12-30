"""打开一对审阅快照，或导出它们的差异补丁与 Markdown 审阅文档。"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import signal
import sys
from typing import Callable, Optional

import open_beyond_compare
import open_difit
import open_pierre_diffs
import open_vscode
import review_markdown
import review_output
import review_patch


DESKTOP_VIEWERS = {
    "beyond-compare": open_beyond_compare,
    "vscode": open_vscode,
}
WEB_VIEWERS = {
    "difit": open_difit,
    "pierre-diffs": open_pierre_diffs,
}
# 查找顺序与 SKILL.md 的查看器表一致。
VIEWER_ORDER = ("pierre-diffs", "difit", "beyond-compare", "vscode")
# Pierre Diffs 离线报告支持的规范语言代码。
SUPPORTED_LANGUAGES = ("en", "zh-CN", "zh-TW", "ja", "ko", "es", "fr", "de", "pt", "ru")
# 允许的 BCP-47 风格语言标签格式（含单字符扩展子标签）。
LANGUAGE_TAG_PATTERN = re.compile(r"^[a-z]{2,3}(?:-[a-z0-9]{1,8})*$")


def normalize_language(raw: str) -> str:
    """
    将输入的语言代码或地区标签规范化为 Pierre Diffs 支持的语言代码。
    """
    normalized = raw.strip().replace("_", "-").lower()
    if not LANGUAGE_TAG_PATTERN.fullmatch(normalized):
        supported = ", ".join(SUPPORTED_LANGUAGES)
        raise ValueError(f"Unsupported language: {raw!r}. Supported languages: {supported}.")

    # 按 BCP-47 主语种与脚本/地区子标签映射到规范代码。
    parts = normalized.split("-")
    primary = parts[0]
    subtags = set(parts[1:])
    if primary == "en":
        return "en"
    if primary == "zh":
        if "hant" in subtags:
            return "zh-TW"
        if "hans" in subtags:
            return "zh-CN"
        if subtags & {"tw", "hk", "mo"}:
            return "zh-TW"
        return "zh-CN"
    if primary in ("ja", "jp"):
        return "ja"
    if primary in ("ko", "kr"):
        return "ko"
    if primary == "es":
        return "es"
    if primary == "fr":
        return "fr"
    if primary == "de":
        return "de"
    if primary == "pt":
        return "pt"
    if primary == "ru":
        return "ru"

    supported = ", ".join(SUPPORTED_LANGUAGES)
    raise ValueError(f"Unsupported language: {raw!r}. Supported languages: {supported}.")


def is_same_or_inside(target: Path, root: Path) -> bool:
    """
    判断目标路径是否等于快照路径或位于快照目录内部（兼容 Python 3.8）。
    """
    target_norm = os.path.normcase(str(target))
    root_norm = os.path.normcase(str(root))
    try:
        return os.path.commonpath((target_norm, root_norm)) == root_norm
    except ValueError:
        return False


def validate_output_path(destination: Path, before: Path, after: Path) -> Path:
    """
    校验导出目标路径位于 Before 与 After 快照之外，返回绝对路径。
    """
    resolved_destination = destination.expanduser().resolve(strict=False)
    if is_same_or_inside(resolved_destination, before) or is_same_or_inside(resolved_destination, after):
        raise ValueError("Output path must be outside both Before and After snapshots.")
    return destination.expanduser().absolute()


def resolve_viewer(viewer: str, explicit_path: Path | None) -> str:
    """
    检查指定查看器的本地依赖，返回用于启动的可执行文件路径。
    """
    if viewer in DESKTOP_VIEWERS:
        return DESKTOP_VIEWERS[viewer].resolve_executable(explicit_path)

    if shutil.which("git") is None:
        raise FileNotFoundError("Git is required for web review.")
    return WEB_VIEWERS[viewer].resolve_executable()


def select_viewer(candidates: tuple[str, ...] = VIEWER_ORDER) -> tuple[str, str]:
    """
    从候选查看器中返回顺序查找到的第一个可用查看器和可执行文件。
    """
    # 这里只检查查看器是否可用。选中后，启动错误由调用方报告。
    failures = []
    for viewer in candidates:
        try:
            executable = resolve_viewer(viewer, None)
        except (OSError, ValueError) as error:
            failures.append(f"{viewer}: {error}")
        else:
            return viewer, executable

    raise ValueError("No review viewer is available.\n" + "\n".join(failures))


def open_comparison(
    requested: str | None,
    explicit_path: Path | None,
    before: Path,
    after: Path,
    language: str = "en",
    title: str = "",
    original_path: Path | None = None,
    include_full_files: bool | None = None,
    *,
    require_pierre: bool = False,
    open_browser: bool = True,
    output_path: Path | None = None,
    overwrite: bool = False,
    wait: bool = False,
    exact_eol: bool = False,
    on_launched: Optional[Callable[[dict], None]] = None,
) -> dict:
    """
    打开对比并返回核验信息。

    include_full_files 控制 Pierre Diffs 的离线全文（None 按体积自动选择、True 包含全部、False 仅差异）；
    open_browser 为假时仅生成 Pierre Diffs 离线 HTML 不拉起浏览器；
    output_path 指定 Pierre Diffs 报告目标路径，overwrite 为真时允许原子替换已有普通文件；
    wait 为真时在前台等待查看器退出；exact_eol 为真时在网页查看器中默认保留逐字节行尾差异。
    """
    # 规范化语言参数并压平标题，确保非法语言代码尽早暴露且自动选择只考虑支持所需特性的查看器。
    language = normalize_language(language)
    title = " ".join(title.split())
    if overwrite and output_path is None:
        raise ValueError("--overwrite requires --output when using a viewer.")
    needs_pierre = (
        require_pierre or
        language != "en" or
        original_path is not None or
        include_full_files is not None or
        not open_browser or
        output_path is not None
    )

    # 校验等待模式和逐字节行尾选项与查看器能力的互斥约束。
    if wait and (requested == "pierre-diffs" or (requested is None and needs_pierre)):
        raise ValueError(
            "--wait is not supported with --viewer pierre-diffs. "
            "Use --no-open to generate the offline HTML report without opening a browser."
        )
    if exact_eol and requested in DESKTOP_VIEWERS:
        raise ValueError("--exact-eol is only supported with --viewer pierre-diffs, --viewer difit, or --markdown-file.")

    if requested is None:
        if needs_pierre:
            candidates: tuple[str, ...] = ("pierre-diffs",)
        else:
            candidate_list = list(VIEWER_ORDER)
            if exact_eol:
                candidate_list = [name for name in candidate_list if name in WEB_VIEWERS]
            if wait:
                candidate_list = [name for name in candidate_list if name != "pierre-diffs"]
            if title:
                candidate_list = [name for name in candidate_list if name != "difit"]
            if not candidate_list:
                raise ValueError("No review viewer supports the requested combination of options.")
            candidates = tuple(candidate_list)
        viewer, executable = select_viewer(candidates)
    else:
        viewer, executable = requested, None

    # 校验 Pierre Diffs 自定义输出路径不落入快照内部。
    validated_output = None
    if output_path is not None:
        validated_output = validate_output_path(output_path, before, after)

    # 显式指定网页查看器时，快照一致可直接返回，无需启动查看器或写入报告文件。
    display_patch = None
    alt_patch = None
    eol_changes: tuple[review_patch.EolChange, ...] = ()
    patch_meta: dict = {}
    if viewer in WEB_VIEWERS:
        raw_patch = review_patch.create_patch(before, after)
        if not raw_patch:
            return {"viewer": viewer, "status": "no-changes"}

        analysis = review_patch.analyze_patch(before, after, raw_patch)
        eol_changes = analysis.eol_changes
        if eol_changes:
            normalized_patch = review_patch.normalize_patch_eol(before, after, raw_patch, eol_changes)
            if exact_eol:
                display_patch = raw_patch
                alt_patch = normalized_patch
                patch_stats = {
                    "files": analysis.files,
                    "additions": analysis.additions,
                    "deletions": analysis.deletions,
                }
            else:
                display_patch = normalized_patch
                alt_patch = raw_patch
                patch_stats = review_patch.summarize_patch(normalized_patch)
            patch_meta = {
                **patch_stats,
                "eol_changes": [change.to_dict() for change in eol_changes],
            }
        else:
            display_patch = raw_patch
            patch_meta = {
                "files": analysis.files,
                "additions": analysis.additions,
                "deletions": analysis.deletions,
            }

    if executable is None:
        executable = resolve_viewer(viewer, explicit_path)

    # 为等待模式透传包含 viewer 字段及补丁统计的就绪通知回调。
    notify_viewer = None
    if on_launched is not None:
        def notify_viewer(viewer_result: dict) -> None:
            """为查看器就绪结果补全 viewer 名称与统计元信息并通知上层输出。"""
            on_launched({"viewer": viewer, **viewer_result, **patch_meta})

    # 只启动选中的查看器。启动错误直接返回给调用方。
    if viewer == "pierre-diffs":
        assert display_patch is not None
        full_patch = None
        if include_full_files is not False:
            raw_full_patch = review_patch.create_patch(before, after, full_context=True)
            if not exact_eol and eol_changes:
                full_patch = review_patch.normalize_patch_eol(
                    before,
                    after,
                    raw_full_patch,
                    eol_changes,
                    full_context=True,
                )
            else:
                full_patch = raw_full_patch
        result = open_pierre_diffs.open_comparison(
            executable,
            display_patch,
            language,
            title,
            original_path=original_path,
            directory=before.is_dir(),
            full_patch=full_patch,
            limit_full_files=include_full_files is None,
            open_browser=open_browser,
            output_path=validated_output,
            overwrite=overwrite,
            eol_changes=eol_changes,
            alternate_patch=alt_patch,
            initial_ignore_eol=not exact_eol,
        )
    elif viewer == "difit":
        assert display_patch is not None
        result = open_difit.open_comparison(
            executable,
            display_patch,
            wait=wait,
            on_launched=notify_viewer,
        )
    elif viewer == "beyond-compare":
        result = open_beyond_compare.launch_comparison(
            executable,
            before,
            after,
            title,
            wait=wait,
            on_launched=notify_viewer,
        )
    else:
        result = open_vscode.open_comparison(
            executable,
            before,
            after,
            title,
            wait=wait,
            on_launched=notify_viewer,
        )
    return {"viewer": viewer, **result, **patch_meta}


def export_patch(
    before: Path,
    after: Path,
    destination: Path,
    *,
    overwrite: bool = False,
) -> dict:
    """
    将两个快照的差异写入补丁文件。overwrite 为真时允许原子替换已有普通文件。
    返回补丁路径、统计摘要或无差异状态。
    """
    if shutil.which("git") is None:
        raise FileNotFoundError("Git is required to export a review patch.")

    destination = validate_output_path(destination, before, after)
    patch = review_patch.create_patch(before, after)
    if not patch:
        return {"status": "no-changes"}

    analysis = review_patch.analyze_patch(before, after, patch)

    # 按 overwrite 策略安全写入补丁文件。
    destination = review_output.write_output_file(destination, patch, overwrite=overwrite)

    result: dict = {
        "status": "generated",
        "patch": str(destination),
        "files": analysis.files,
        "additions": analysis.additions,
        "deletions": analysis.deletions,
    }
    if analysis.eol_changes:
        result["eol_changes"] = [change.to_dict() for change in analysis.eol_changes]
    return result


def export_markdown_file(
    before: Path,
    after: Path,
    destination: Path,
    title: str = "",
    *,
    exact_eol: bool = False,
    overwrite: bool = False,
) -> dict:
    """
    将两个快照的差异导出为按文件分节的 Markdown 审阅文档。overwrite 为真时允许原子替换已有普通文件。
    返回文件路径、统计及行尾变化或无差异状态。
    """
    if shutil.which("git") is None:
        raise FileNotFoundError("Git is required to export a Markdown review.")

    destination = validate_output_path(destination, before, after)
    raw_patch = review_patch.create_patch(before, after)
    if not raw_patch:
        return {"status": "no-changes"}

    analysis = review_patch.analyze_patch(before, after, raw_patch)
    display_patch = raw_patch
    if not exact_eol and analysis.eol_changes:
        display_patch = review_patch.normalize_patch_eol(before, after, raw_patch, analysis.eol_changes)

    return review_markdown.export_markdown(
        display_patch,
        destination,
        title=title,
        eol_changes=analysis.eol_changes,
        overwrite=overwrite,
    )


def main() -> None:
    """
    核对快照，打开对比或导出补丁与 Markdown 审阅文档，并输出核验所需信息。
    """
    parser = argparse.ArgumentParser(
        description="Open a comparison or export a patch or Markdown review from two snapshots."
    )
    parser.add_argument("before", type=Path, help="Baseline file or directory on the left")
    parser.add_argument("proposed", type=Path, metavar="after", help="File or directory on the right")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--viewer", choices=VIEWER_ORDER, help="Select a viewer")
    mode.add_argument("--patch-file", type=Path, metavar="PATH", help="Write a review patch to a file")
    mode.add_argument(
        "--markdown-file",
        type=Path,
        metavar="PATH",
        help="Write a per-file Markdown diff review to a file",
    )
    parser.add_argument("--executable", type=Path, help="Path to the desktop viewer executable")
    parser.add_argument(
        "--language",
        default=None,
        help="Initial language of the Pierre Diffs report (en, zh-CN, zh-TW, ja, ko, es, fr, de, pt, ru; regional tags normalize automatically)",
    )
    parser.add_argument("--title", default="", help="Review title for supported viewers and Markdown exports")
    parser.add_argument("--original-path", type=Path, help="Original project path for copying paths in Pierre Diffs")
    full_files_mode = parser.add_mutually_exclusive_group()
    full_files_mode.add_argument(
        "--include-full-files", action="store_true",
        help="Embed all changed text files in Pierre Diffs, regardless of report size",
    )
    full_files_mode.add_argument(
        "--diff-only", dest="include_full_files", action="store_false",
        help="Omit extra full-file context from the Pierre Diffs report",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Generate the Pierre Diffs offline HTML report without launching a browser",
    )
    parser.add_argument(
        "--output",
        type=Path,
        metavar="PATH",
        help="Write the Pierre Diffs offline HTML report to a file path",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Allow overwriting an existing regular file at --output, --patch-file, or --markdown-file",
    )
    parser.add_argument(
        "--wait",
        action="store_true",
        help="Keep difit, Beyond Compare, or VS Code running in the foreground until review ends",
    )
    parser.add_argument(
        "--exact-eol",
        action="store_true",
        help="Keep byte-exact CRLF/LF line-ending differences in hunks for pierre-diffs, difit, or --markdown-file",
    )
    parser.set_defaults(include_full_files=None)
    args = parser.parse_args()

    # 校验模式与查看器专属参数的组合，避免静默忽略。
    if args.overwrite and args.output is None and args.patch_file is None and args.markdown_file is None:
        parser.error("--overwrite requires --output, --patch-file, or --markdown-file.")

    pierre_only_used = (
        args.language is not None or
        args.original_path is not None or
        args.include_full_files is not None or
        args.no_open or
        args.output is not None
    )
    if args.patch_file is not None:
        if args.executable is not None or args.title or pierre_only_used or args.wait or args.exact_eol:
            parser.error(
                "--patch-file cannot be combined with viewer options "
                "(--executable, --title, --language, --original-path, --include-full-files, "
                "--diff-only, --no-open, --output, --wait, --exact-eol)."
            )
    elif args.markdown_file is not None:
        if args.executable is not None or pierre_only_used or args.wait:
            parser.error(
                "--markdown-file cannot be combined with viewer options "
                "(--executable, --language, --original-path, --include-full-files, "
                "--diff-only, --no-open, --output, --wait)."
            )
    else:
        if args.executable is not None and args.viewer not in DESKTOP_VIEWERS:
            parser.error("--executable requires --viewer beyond-compare or --viewer vscode.")
        if args.viewer is not None and args.viewer != "pierre-diffs" and pierre_only_used:
            parser.error(
                "--language, --original-path, --include-full-files, --diff-only, --no-open, and --output "
                "are only supported with --viewer pierre-diffs."
            )
        if args.viewer == "difit" and args.title:
            parser.error("--title is not supported with --viewer difit.")
        if args.viewer in DESKTOP_VIEWERS and args.exact_eol:
            parser.error(
                "--exact-eol is only supported with --viewer pierre-diffs, --viewer difit, or --markdown-file."
            )
        if args.wait and (args.viewer == "pierre-diffs" or (args.viewer is None and pierre_only_used)):
            parser.error(
                "--wait cannot be combined with --viewer pierre-diffs or Pierre Diffs options "
                "(--language, --original-path, --include-full-files, --diff-only, --no-open, --output)."
            )
        if args.wait and args.exact_eol and args.title and args.viewer is None:
            parser.error("--exact-eol with --wait and --title has no compatible viewer.")

    language = args.language if args.language is not None else "en"
    emitted = False

    def emit_result(result_payload: dict) -> None:
        """
        转义 JSON 中的 Unicode 路径并立即刷新标准输出，确保整个生命周期仅输出一行合法 JSON。
        """
        nonlocal emitted
        if emitted:
            return
        print(json.dumps({"before": str(before), "proposed": str(proposed), **result_payload}), flush=True)
        emitted = True

    previous_sigterm = None
    if args.wait and hasattr(signal, "SIGTERM"):
        def handle_sigterm(signum: int, _frame: object) -> None:
            """收到 SIGTERM 时转为 SystemExit，确保等待模式执行清理逻辑。"""
            raise SystemExit(128 + signum)

        previous_sigterm = signal.signal(signal.SIGTERM, handle_sigterm)

    try:
        # 核对左右快照的路径和类型。
        before = args.before.expanduser().resolve(strict=True)
        proposed = args.proposed.expanduser().resolve(strict=True)
        if before == proposed:
            raise ValueError("Before and After must be different paths.")
        if not ((before.is_dir() and proposed.is_dir()) or (before.is_file() and proposed.is_file())):
            raise ValueError("Supply either two files or two directories.")

        # 导出补丁或 Markdown 审阅文档不需要查找或启动查看器。
        if args.patch_file is not None:
            result = export_patch(before, proposed, args.patch_file, overwrite=args.overwrite)
        elif args.markdown_file is not None:
            result = export_markdown_file(
                before,
                proposed,
                args.markdown_file,
                title=args.title,
                exact_eol=args.exact_eol,
                overwrite=args.overwrite,
            )
        else:
            result = open_comparison(
                args.viewer,
                args.executable,
                before,
                proposed,
                language,
                args.title,
                args.original_path,
                include_full_files=args.include_full_files,
                require_pierre=pierre_only_used,
                open_browser=not args.no_open,
                output_path=args.output,
                overwrite=args.overwrite,
                wait=args.wait,
                exact_eol=args.exact_eol,
                on_launched=emit_result if args.wait else None,
            )
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    finally:
        if previous_sigterm is not None:
            signal.signal(signal.SIGTERM, previous_sigterm)

    if not emitted:
        emit_result(result)


if __name__ == "__main__":
    main()
