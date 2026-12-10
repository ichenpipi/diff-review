"""从本地审阅快照生成网页查看器使用的 Git 补丁。"""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess


# Git C 风格引号转义映射。
GIT_CONTROL_ESCAPES = {
    0x07: b"\\a",
    0x08: b"\\b",
    0x09: b"\\t",
    0x0A: b"\\n",
    0x0B: b"\\v",
    0x0C: b"\\f",
    0x0D: b"\\r",
    0x22: b'\\"',
    0x5C: b"\\\\",
}


def git_escape_path(text: str) -> bytes:
    """
    按 core.quotePath=false 的 Git C 风格引号规则转义路径，保留非 ASCII 字节原样。
    """
    escaped = bytearray()
    for byte in os.fsencode(text):
        if byte in GIT_CONTROL_ESCAPES:
            escaped.extend(GIT_CONTROL_ESCAPES[byte])
        elif byte < 0x20 or byte == 0x7F:
            escaped.extend(f"\\{byte:03o}".encode("ascii"))
        else:
            escaped.append(byte)
    return bytes(escaped)


def strip_snapshot_roots(patch: bytes, paths: tuple[str, str], directories: bool) -> bytes:
    """
    去掉 Git 补丁头中的快照根路径，保留文件相对路径和原始改动内容。
    """
    roots = []
    for path in paths:
        root = Path(path) if directories else Path(path).parent
        if root == Path("."):
            roots.append(b"")
        else:
            # 避免盘符根路径（如 C:/）拼接出双斜杠。
            root_posix = root.as_posix().rstrip("/") + "/"
            roots.append(git_escape_path(root_posix))

    before_root, after_root = roots
    path_lines = re.compile(rb"^(?:diff --git |--- |\+\+\+ |Binary files )[^\n]*", re.MULTILINE)
    quoted_path = re.compile(rb'"([ab]/)\\t((?:\\.|[^"\\])+)"')
    rename_from = re.compile(rb'^(rename from "?)' + re.escape(before_root), re.MULTILINE)
    rename_to = re.compile(rb'^(rename to "?)' + re.escape(after_root), re.MULTILINE)

    # 只改 Git 文件头。修改块可能包含与补丁头相同的文本。
    blocks = re.split(rb"(?m)(?=^diff --git )", patch)
    for index, block in enumerate(blocks):
        header, separator, content = block.partition(b"\n@@ ")

        # 新增和删除只有一侧存在，Git 在 diff --git 两侧都使用存在的路径。
        left_root, right_root = before_root, after_root
        if b"\nnew file mode " in header:
            left_root = after_root
        elif b"\ndeleted file mode " in header:
            right_root = before_root

        def relative_path(match: re.Match[bytes]) -> bytes:
            """
            返回带引号的 Git 路径，去掉临时标记和对应的快照根目录。
            """
            prefix, name = match.groups()
            root = left_root if prefix == b"a/" else right_root
            if name.startswith(root):
                name = name[len(root):]
            return b'"' + prefix + name + b'"'

        header = path_lines.sub(lambda line: quoted_path.sub(relative_path, line[0]), header)
        header = rename_from.sub(rb"\1", header)
        header = rename_to.sub(rb"\1", header)
        blocks[index] = header + separator + content

    return b"".join(blocks)


def create_patch(before: Path, after: Path, *, full_context: bool = False) -> bytes:
    """
    对比两个本地快照，返回 Git 补丁。full_context 为真时包含变更文件的全部上下文。
    相同内容返回空字节串。
    """
    if shutil.which("git") is None:
        raise FileNotFoundError("Git is required to compare review snapshots.")

    # 使用共同父目录中的相对路径，让网页上的文件名易于辨认。
    # 相对路径为 "-" 时退回绝对路径，避免 git diff --no-index 将 "-" 当作标准输入。
    try:
        directory = os.path.commonpath((before.parent, after.parent))
        paths = (
            Path(os.path.relpath(before, directory)).as_posix(),
            Path(os.path.relpath(after, directory)).as_posix(),
        )
        if "-" in paths:
            directory = None
            paths = (before.as_posix(), after.as_posix())
    except ValueError:
        # Windows 跨盘路径没有共同父目录。
        directory = None
        paths = (before.as_posix(), after.as_posix())

    # 隔离外部仓库的 .gitattributes、全局/系统 Git 配置和 GIT_* 环境变量，确保逐字节按快照内容生成补丁。
    git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    git_env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_DIR": os.devnull,
    })

    # 保留空白差异和改名，同时显式指定上下文行数，避免受用户配置或外部查看器影响。
    command = [
        "git", "-c", "core.quotePath=false", "-c", "core.autocrlf=false",
        "-c", "core.attributesFile=", "-c", "diff.suppressBlankEmpty=false",
        "diff", "--no-index", "--no-ext-diff", "--no-textconv", "--no-color", "--find-renames",
        # 在路径前缀加制表符，让 Git 对路径统一加引号。输出前移除标记。
        "--src-prefix=a/\t", "--dst-prefix=b/\t",
    ]
    if full_context:
        # Git 合并变更块时会把上下文行数乘以二，再加上块间行数。
        # 上下文覆盖 Git 支持的文本文件。块间行数设为 0，避免 Windows 上的计算溢出。
        command.extend(("--unified=1073741823", "--inter-hunk-context=0"))
    else:
        command.append("--unified=3")
    command.extend(("--", *paths))
    result = subprocess.run(
        command,
        cwd=directory,
        env=git_env,
        capture_output=True,
        check=False,
    )
    if result.returncode not in (0, 1) or (result.returncode == 1 and not result.stdout):
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(message or f"Git could not compare the snapshots ({result.returncode}).")

    return strip_snapshot_roots(result.stdout, paths, before.is_dir())
