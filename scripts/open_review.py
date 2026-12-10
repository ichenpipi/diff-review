"""打开一对审阅快照，或导出它们的差异补丁。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import shutil

import open_beyond_compare
import open_difit
import open_pierre_diffs
import open_vscode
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
) -> dict:
    """
    打开对比并返回核验信息。include_full_files 控制 Pierre Diffs 的离线全文。
    传 None 时按体积自动选择，传 True 时包含全部，传 False 时只显示差异。
    """
    # 规范化语言参数并压平标题，确保非法语言代码尽早暴露且自动选择只考虑支持所需特性的查看器。
    language = normalize_language(language)
    title = " ".join(title.split())

    if requested is None:
        if require_pierre or language != "en" or original_path is not None or include_full_files is not None:
            candidates: tuple[str, ...] = ("pierre-diffs",)
        elif title:
            candidates = tuple(name for name in VIEWER_ORDER if name != "difit")
        else:
            candidates = VIEWER_ORDER
        viewer, executable = select_viewer(candidates)
    else:
        viewer, executable = requested, None

    # 显式指定网页查看器时，快照一致可直接返回，无需启动查看器。
    patch = None
    if viewer in WEB_VIEWERS:
        patch = review_patch.create_patch(before, after)
        if not patch:
            return {"viewer": viewer, "status": "no-changes"}

    if executable is None:
        executable = resolve_viewer(viewer, explicit_path)

    # 只启动选中的查看器。启动错误直接返回给调用方。
    if viewer == "pierre-diffs":
        full_patch = None
        if include_full_files is not False:
            full_patch = review_patch.create_patch(before, after, full_context=True)
        result = open_pierre_diffs.open_comparison(
            executable, patch, language, title,
            original_path=original_path, directory=before.is_dir(), full_patch=full_patch,
            limit_full_files=include_full_files is None,
        )
    elif patch is not None:
        result = WEB_VIEWERS[viewer].open_comparison(executable, patch)
    elif viewer == "beyond-compare":
        process = open_beyond_compare.open_comparison(executable, before, after, title)
        result = {"pid": process.pid}
    else:
        result = open_vscode.open_comparison(executable, before, after, title)
    return {"viewer": viewer, **result}


def export_patch(before: Path, after: Path, destination: Path) -> dict[str, str]:
    """
    将两个快照的差异写入新文件。返回补丁路径或无差异状态。
    """
    if shutil.which("git") is None:
        raise FileNotFoundError("Git is required to export a review patch.")

    patch = review_patch.create_patch(before, after)
    if not patch:
        return {"status": "no-changes"}

    # 独占创建补丁文件，避免覆盖已有的文件。
    destination = destination.expanduser().absolute()
    output = destination.open("xb")
    try:
        with output:
            output.write(patch)
    except OSError:
        destination.unlink(missing_ok=True)
        raise
    return {"status": "generated", "patch": str(destination)}


def main() -> None:
    """
    核对快照，打开对比或导出补丁，并输出核验所需信息。
    """
    parser = argparse.ArgumentParser(description="Open a comparison or export a patch from two review snapshots.")
    parser.add_argument("before", type=Path, help="Baseline file or directory on the left")
    parser.add_argument("proposed", type=Path, metavar="after", help="File or directory on the right")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--viewer", choices=VIEWER_ORDER, help="Select a viewer")
    mode.add_argument("--patch-file", type=Path, metavar="PATH", help="Write a review patch to a new file")
    parser.add_argument("--executable", type=Path, help="Path to the desktop viewer executable")
    parser.add_argument(
        "--language",
        default=None,
        help="Initial language of the Pierre Diffs report (en, zh-CN, zh-TW, ja, ko, es, fr, de, pt, ru; regional tags normalize automatically)",
    )
    parser.add_argument("--title", default="", help="Review title for supported viewers")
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
    parser.set_defaults(include_full_files=None)
    args = parser.parse_args()

    # 校验模式与查看器专属参数的组合，避免静默忽略。
    pierre_only_used = (
        args.language is not None or
        args.original_path is not None or
        args.include_full_files is not None
    )
    if args.patch_file is not None:
        if args.executable is not None or args.title or pierre_only_used:
            parser.error(
                "--patch-file cannot be combined with viewer options "
                "(--executable, --title, --language, --original-path, --include-full-files, --diff-only)."
            )
    else:
        if args.executable is not None and args.viewer not in DESKTOP_VIEWERS:
            parser.error("--executable requires --viewer beyond-compare or --viewer vscode.")
        if args.viewer is not None and args.viewer != "pierre-diffs" and pierre_only_used:
            parser.error(
                "--language, --original-path, --include-full-files, and --diff-only "
                "are only supported with --viewer pierre-diffs."
            )
        if args.viewer == "difit" and args.title:
            parser.error("--title is not supported with --viewer difit.")

    language = args.language if args.language is not None else "en"

    try:
        # 核对左右快照的路径和类型。
        before = args.before.expanduser().resolve(strict=True)
        proposed = args.proposed.expanduser().resolve(strict=True)
        if before == proposed:
            raise ValueError("Before and After must be different paths.")
        if not ((before.is_dir() and proposed.is_dir()) or (before.is_file() and proposed.is_file())):
            raise ValueError("Supply either two files or two directories.")

        # 导出补丁不需要查找或启动查看器。
        if args.patch_file is not None:
            result = export_patch(before, proposed, args.patch_file)
        else:
            result = open_comparison(
                args.viewer, args.executable, before, proposed, language, args.title, args.original_path,
                include_full_files=args.include_full_files,
                require_pierre=pierre_only_used,
            )
        result = {"before": str(before), "proposed": str(proposed), **result}
    except (OSError, ValueError) as error:
        parser.error(str(error))

    # 转义 JSON 中的 Unicode 路径，使输出适用于不同编码的终端。
    print(json.dumps(result))


if __name__ == "__main__":
    main()
