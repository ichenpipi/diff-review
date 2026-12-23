"""从本地审阅快照生成网页查看器与导出模式使用的 Git 补丁及行尾分析结果。"""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Dict, List, Optional, Sequence, Set, Tuple


# Git C 风格引号转义映射（路径编码方向）。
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

# Git C 风格引号路径中的单字符控制转义映射（路径解码方向）。
GIT_UNESCAPE_MAP = {
    ord("a"): 0x07,
    ord("b"): 0x08,
    ord("f"): 0x0C,
    ord("n"): 0x0A,
    ord("r"): 0x0D,
    ord("t"): 0x09,
    ord("v"): 0x0B,
    ord("\\"): 0x5C,
    ord('"'): 0x22,
}


@dataclass(frozen=True)
class EolChange:
    """
    表示单个变更文件在前后快照之间的行尾格式变化信息。
    """

    # 变更后的相对路径
    path: str

    # 变更前的相对路径（非改名时与 path 相同）
    prev_path: str

    # 变更前的行尾类型（LF、CRLF、CR、Mixed 或 none）
    before: str

    # 变更后的行尾类型（LF、CRLF、CR、Mixed 或 none）
    after: str

    # 是否仅发生 CRLF 与 LF 互转且无正文内容变化
    eol_only: bool

    def to_dict(self) -> Dict[str, object]:
        """
        序列化为对外 JSON 输出使用的紧凑字典。
        """
        payload: Dict[str, object] = {
            "path": self.path,
            "before": self.before,
            "after": self.after,
            "eol_only": self.eol_only,
        }
        if self.prev_path != self.path:
            payload["prev_path"] = self.prev_path
        return payload


@dataclass(frozen=True)
class PatchAnalysis:
    """
    汇总补丁的文件与增删行统计以及检测到的行尾格式变化列表。
    """

    # 补丁包含的文件总数
    files: int

    # 全部文本变更块内的新增行数
    additions: int

    # 全部文本变更块内的删除行数
    deletions: int

    # 检测到的行尾格式变化明细（按补丁文件顺序排列）
    eol_changes: Tuple[EolChange, ...]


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


def unescape_git_path(raw: bytes) -> str:
    """
    还原 Git 补丁头中的路径字符串，兼容 C 风格双引号转义与非 ASCII 原始字节。
    """
    if len(raw) >= 2 and raw[0] == 0x22 and raw[-1] == 0x22:
        inner = raw[1:-1]
        decoded = bytearray()
        index = 0
        length = len(inner)
        while index < length:
            current = inner[index]
            if current == 0x5C and index + 1 < length:
                next_byte = inner[index + 1]
                if next_byte in GIT_UNESCAPE_MAP:
                    decoded.append(GIT_UNESCAPE_MAP[next_byte])
                    index += 2
                    continue
                if index + 3 < length:
                    octal_slice = inner[index + 1:index + 4]
                    if all(0x30 <= byte <= 0x37 for byte in octal_slice):
                        decoded.append(int(octal_slice.decode("ascii"), 8))
                        index += 4
                        continue
            decoded.append(current)
            index += 1
        return decoded.decode("utf-8", errors="replace")
    return raw.decode("utf-8", errors="replace")


def strip_git_prefix(path_text: str, prefix: str) -> str:
    """
    移除 Git 补丁路径开头的 a/ 或 b/ 前缀（兼容 Python 3.8）。
    """
    if path_text.startswith(prefix):
        return path_text[len(prefix):]
    return path_text


def read_git_header_token(line: bytes, start: int) -> Tuple[bytes, int]:
    """
    从 diff --git 头部行中读取单个路径标记，支持带转义的双引号路径。
    """
    length = len(line)
    while start < length and line[start] == 0x20:
        start += 1
    if start >= length:
        return b"", start

    # 双引号包裹的路径逐字节扫描至未转义的结束双引号。
    if line[start] == 0x22:
        index = start + 1
        while index < length:
            if line[index] == 0x5C and index + 1 < length:
                index += 2
                continue
            if line[index] == 0x22:
                return line[start:index + 1], index + 1
            index += 1
        return line[start:], length

    # 未加引号的路径按 " b/" 分隔符或行尾切分。
    separator = line.find(b" b/", start)
    if separator != -1:
        return line[start:separator], separator + 1
    return line[start:], length


def parse_diff_git_line(line: bytes) -> Tuple[str, str]:
    """
    解析 diff --git 头部行，提取左右两侧相对路径。
    """
    rest = line[len(b"diff --git "):]
    left_raw, next_pos = read_git_header_token(rest, 0)
    right_raw, _ = read_git_header_token(rest, next_pos)
    old_path = strip_git_prefix(unescape_git_path(left_raw), "a/")
    new_path = strip_git_prefix(unescape_git_path(right_raw), "b/")
    return old_path, new_path


def split_patch_blocks(patch: bytes) -> List[bytes]:
    """
    将完整 Git 补丁按 diff --git 边界拆分为单文件补丁块列表。
    """
    if not patch:
        return []
    return [block for block in re.split(rb"(?m)(?=^diff --git )", patch) if block.startswith(b"diff --git ")]


def detect_eol(data: bytes) -> str:
    """
    统计文本字节流的行尾格式，返回 LF、CRLF、CR、Mixed 或 none。
    """
    crlf_count = data.count(b"\r\n")
    lf_count = data.count(b"\n") - crlf_count
    cr_count = data.count(b"\r") - crlf_count

    # 按实际出现过的行尾种类判定单一或混合格式。
    kinds: List[str] = []
    if crlf_count > 0:
        kinds.append("CRLF")
    if lf_count > 0:
        kinds.append("LF")
    if cr_count > 0:
        kinds.append("CR")

    if not kinds:
        return "none"
    if len(kinds) == 1:
        return kinds[0]
    return "Mixed"


def summarize_patch(patch: bytes) -> Dict[str, int]:
    """
    统计补丁中的变更文件数以及 @@ 变更块内的实际增删行数。
    """
    blocks = split_patch_blocks(patch)
    additions = 0
    deletions = 0

    # 仅统计 @@ 之后的真实增删行，不把 +++ / --- 头计入行数。
    for block in blocks:
        in_hunks = False
        for raw_line in block.split(b"\n"):
            if not in_hunks:
                if raw_line.startswith(b"@@ "):
                    in_hunks = True
                continue
            if raw_line.startswith(b"@@ ") or raw_line.startswith(b"\\ "):
                continue
            if raw_line.startswith(b"+"):
                additions += 1
            elif raw_line.startswith(b"-"):
                deletions += 1

    return {
        "files": len(blocks),
        "additions": additions,
        "deletions": deletions,
    }


def _build_isolated_git_env() -> Dict[str, str]:
    """
    构造隔离外部仓库、全局/系统 Git 配置及 GIT_* 环境变量的执行环境。
    """
    git_env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    git_env.update({
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_DIR": os.devnull,
    })
    return git_env


def _run_git_diff_no_index(
    paths: Tuple[str, str],
    directory: Optional[str],
    *,
    full_context: bool = False,
    find_renames: bool = True,
) -> bytes:
    """
    以隔离配置运行 git diff --no-index 并返回原始标准输出字节流。
    """
    # 保留空白差异并显式指定上下文行数，避免受用户配置或外部查看器影响。
    command = [
        "git", "-c", "core.quotePath=false", "-c", "core.autocrlf=false",
        "-c", "core.attributesFile=", "-c", "diff.suppressBlankEmpty=false",
        "diff", "--no-index", "--no-ext-diff", "--no-textconv", "--no-color",
        "--find-renames" if find_renames else "--no-renames",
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
        env=_build_isolated_git_env(),
        capture_output=True,
        check=False,
    )
    if result.returncode not in (0, 1) or (result.returncode == 1 and not result.stdout):
        message = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(message or f"Git could not compare the snapshots ({result.returncode}).")
    return result.stdout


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
        directory: Optional[str] = os.path.commonpath((before.parent, after.parent))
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

    raw_output = _run_git_diff_no_index(paths, directory, full_context=full_context, find_renames=True)
    return strip_snapshot_roots(raw_output, paths, before.is_dir())


def _resolve_snapshot_file(root: Path, rel_path: str, is_dir: bool) -> Optional[Path]:
    """
    根据补丁中的相对路径定位快照中的常规文件，符号链接或越界路径返回 None。
    """
    if not is_dir:
        try:
            if root.is_file() and not root.is_symlink():
                return root
        except OSError:
            return None
        return None

    if "\\" in rel_path:
        return None
    parts = [part for part in rel_path.split("/") if part]
    if not parts or any(part in (".", "..") or ":" in part for part in parts):
        return None

    # 校验解析后的真实路径仍落在快照根目录内，防止经由符号链接目录越界读取。
    try:
        candidate = root.joinpath(*parts)
        if not candidate.is_file() or candidate.is_symlink():
            return None
        root_norm = os.path.normcase(str(root.resolve()))
        candidate_norm = os.path.normcase(str(candidate.resolve()))
        if os.path.commonpath((root_norm, candidate_norm)) != root_norm:
            return None
        return candidate
    except (OSError, ValueError):
        return None


def _parse_block_identity_and_flags(block: bytes) -> Tuple[str, str, bool, bool, bool, bool]:
    """
    提取单个补丁块的左右相对路径以及新增、删除、二进制和符号链接标记。
    """
    lines = block.split(b"\n")
    first_line = lines[0][:-1] if lines[0].endswith(b"\r") else lines[0]
    old_path, new_path = parse_diff_git_line(first_line)
    is_added = False
    is_deleted = False
    is_binary = False
    is_symlink = False

    # 扫描文件头元信息，遇到首个变更块边界立即停止。
    for raw_line in lines[1:]:
        line = raw_line[:-1] if raw_line.endswith(b"\r") else raw_line
        if line.startswith(b"@@ "):
            break
        if line.startswith(b"new file mode "):
            is_added = True
            if line.endswith(b"120000"):
                is_symlink = True
        elif line.startswith(b"deleted file mode "):
            is_deleted = True
            if line.endswith(b"120000"):
                is_symlink = True
        elif line.startswith(b"old mode ") or line.startswith(b"new mode "):
            if line.endswith(b"120000"):
                is_symlink = True
        elif line.startswith(b"index "):
            if line.endswith(b" 120000"):
                is_symlink = True
        elif line.startswith(b"rename from "):
            old_path = unescape_git_path(line[len(b"rename from "):])
        elif line.startswith(b"rename to "):
            new_path = unescape_git_path(line[len(b"rename to "):])
        elif line.startswith(b"Binary files ") or line == b"GIT binary patch":
            is_binary = True

    return old_path, new_path, is_added, is_deleted, is_binary, is_symlink


def _has_crlf_only_hunk_overlap(block: bytes) -> bool:
    """
    检查单个补丁块的同一变更块内是否存在仅差行尾 CR 字节的对应增删行。
    """
    in_hunk = False
    minus_cr: Set[bytes] = set()
    minus_no_cr: Set[bytes] = set()
    plus_cr: Set[bytes] = set()
    plus_no_cr: Set[bytes] = set()

    for raw_line in block.split(b"\n"):
        if raw_line.startswith(b"@@ "):
            if in_hunk and ((minus_cr & plus_no_cr) or (minus_no_cr & plus_cr)):
                return True
            in_hunk = True
            minus_cr.clear()
            minus_no_cr.clear()
            plus_cr.clear()
            plus_no_cr.clear()
            continue
        if not in_hunk or raw_line.startswith(b"\\ "):
            continue
        if raw_line.startswith(b"-"):
            body = raw_line[1:]
            if body.endswith(b"\r"):
                minus_cr.add(body[:-1])
            else:
                minus_no_cr.add(body)
        elif raw_line.startswith(b"+"):
            body = raw_line[1:]
            if body.endswith(b"\r"):
                plus_cr.add(body[:-1])
            else:
                plus_no_cr.add(body)

    return in_hunk and bool((minus_cr & plus_no_cr) or (minus_no_cr & plus_cr))


def analyze_patch(before: Path, after: Path, patch: bytes) -> PatchAnalysis:
    """
    统计补丁文件与增删行数，并对照本地快照检测各文本文件的行尾格式变化。
    """
    summary = summarize_patch(patch)
    if not patch:
        return PatchAnalysis(files=0, additions=0, deletions=0, eol_changes=())

    is_dir = before.is_dir()
    eol_changes: List[EolChange] = []

    # 仅对两端均为常规文本文件的修改或改名条目读取字节并判断行尾变化。
    for block in split_patch_blocks(patch):
        old_path, new_path, is_added, is_deleted, is_binary, is_symlink = _parse_block_identity_and_flags(block)
        if is_added or is_deleted or is_binary or is_symlink:
            continue

        before_file = _resolve_snapshot_file(before, old_path, is_dir)
        after_file = _resolve_snapshot_file(after, new_path, is_dir)
        if before_file is None or after_file is None:
            continue

        try:
            before_bytes = before_file.read_bytes()
            after_bytes = after_file.read_bytes()
        except OSError:
            continue

        # 跳过包含空字节的二进制文件。
        if b"\x00" in before_bytes or b"\x00" in after_bytes:
            continue

        before_eol = detect_eol(before_bytes)
        after_eol = detect_eol(after_bytes)
        norm_before = before_bytes.replace(b"\r\n", b"\n")
        norm_after = after_bytes.replace(b"\r\n", b"\n")

        # 优先判定仅 CRLF/LF 行尾变化，其次判定整体行尾类型切换或混合文件内行尾互转。
        if before_bytes != after_bytes and norm_before == norm_after:
            eol_changes.append(
                EolChange(
                    path=new_path,
                    prev_path=old_path,
                    before=before_eol,
                    after=after_eol,
                    eol_only=True,
                )
            )
            continue

        has_style_transition = (
            before_eol != after_eol and
            before_eol != "none" and
            after_eol != "none"
        )
        if has_style_transition or _has_crlf_only_hunk_overlap(block):
            eol_changes.append(
                EolChange(
                    path=new_path,
                    prev_path=old_path,
                    before=before_eol,
                    after=after_eol,
                    eol_only=False,
                )
            )

    return PatchAnalysis(
        files=summary["files"],
        additions=summary["additions"],
        deletions=summary["deletions"],
        eol_changes=tuple(eol_changes),
    )


def _split_block_headers(block: bytes) -> Tuple[bytes, bytes]:
    """
    将单个补丁块头部拆分为元信息头（至 index 行）与文件对头（--- / +++ 行）。
    """
    lines = block.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()

    meta_lines: List[bytes] = []
    pair_lines: List[bytes] = []
    seen_pair = False

    # 遇到首个 @@ 变更块即停止，保证不把正文行并入文件头。
    for line in lines:
        if line.startswith(b"@@ "):
            break
        if line.startswith(b"--- ") or line.startswith(b"+++ "):
            seen_pair = True
            pair_lines.append(line)
        elif not seen_pair:
            meta_lines.append(line)

    meta_header = b"\n".join(meta_lines) + b"\n" if meta_lines else b""
    pair_header = b"\n".join(pair_lines) + b"\n" if pair_lines else b""
    return meta_header, pair_header


def normalize_patch_eol(
    before: Path,
    after: Path,
    patch: bytes,
    eol_changes: Sequence[EolChange],
    *,
    full_context: bool = False,
) -> bytes:
    """
    将受 CRLF 与 LF 行尾差异影响的文件补丁块替换为无损行尾规范化后的变更块。

    仅对存在行尾变化的文件对执行一次批量 git diff，完整保留文件末尾换行符、
    行尾空格、改名、权限与二进制差异；仅行尾变化的文件保留元信息头以维持文件列表完整。
    """
    if not patch or not eol_changes:
        return patch

    is_dir = before.is_dir()
    blocks = split_patch_blocks(patch)
    changes_by_pair: Dict[Tuple[str, str], EolChange] = {
        (change.prev_path, change.path): change
        for change in eol_changes
    }
    staged_pairs: Dict[int, Tuple[bytes, bytes]] = {}
    matched_changes: Dict[int, EolChange] = {}

    # 筛选真正需要重新比对正文的文件对，仅行尾变化或无 CRLF 字节的文件跳过子进程开销。
    for block_index, block in enumerate(blocks):
        old_path, new_path, is_added, is_deleted, is_binary, is_symlink = _parse_block_identity_and_flags(block)
        if is_added or is_deleted or is_binary or is_symlink:
            continue
        change = changes_by_pair.get((old_path, new_path))
        if change is None:
            continue
        matched_changes[block_index] = change
        if change.eol_only:
            continue

        before_file = _resolve_snapshot_file(before, old_path, is_dir)
        after_file = _resolve_snapshot_file(after, new_path, is_dir)
        if before_file is None or after_file is None:
            continue
        try:
            before_bytes = before_file.read_bytes()
            after_bytes = after_file.read_bytes()
        except OSError:
            continue
        norm_before = before_bytes.replace(b"\r\n", b"\n")
        norm_after = after_bytes.replace(b"\r\n", b"\n")
        if before_bytes != norm_before or after_bytes != norm_after:
            staged_pairs[block_index] = (norm_before, norm_after)

    if not matched_changes:
        return patch

    # 将需要规范化的文件对写入单个临时目录对，用一次 git diff --no-index 完成全部正文重算。
    normalized_hunks: Dict[int, bytes] = {}
    if staged_pairs:
        if shutil.which("git") is None:
            raise FileNotFoundError("Git is required to compare review snapshots.")
        with tempfile.TemporaryDirectory(prefix="diff-review-eol-") as temp_root:
            temp_path = Path(temp_root)
            norm_before_dir = temp_path / "before"
            norm_after_dir = temp_path / "after"
            norm_before_dir.mkdir()
            norm_after_dir.mkdir()
            for block_index, (norm_before, norm_after) in staged_pairs.items():
                name = str(block_index)
                (norm_before_dir / name).write_bytes(norm_before)
                (norm_after_dir / name).write_bytes(norm_after)

            raw_norm = _run_git_diff_no_index(
                ("before", "after"),
                str(temp_path),
                full_context=full_context,
                find_renames=False,
            )
            stripped_norm = strip_snapshot_roots(raw_norm, ("before", "after"), True)
            for norm_block in split_patch_blocks(stripped_norm):
                first_line = norm_block.split(b"\n", 1)[0]
                _, norm_name = parse_diff_git_line(first_line)
                if not norm_name.isdigit():
                    continue
                _, separator, hunk_tail = norm_block.partition(b"\n@@ ")
                if separator:
                    normalized_hunks[int(norm_name)] = b"@@ " + hunk_tail

    # 按原补丁块顺序重组，保留原文件头元信息，仅替换正文变更块。
    rebuilt: List[bytes] = []
    for block_index, block in enumerate(blocks):
        change = matched_changes.get(block_index)
        if change is None:
            rebuilt.append(block)
            continue

        meta_header, pair_header = _split_block_headers(block)
        if change.eol_only:
            rebuilt.append(meta_header)
            continue

        if block_index not in staged_pairs:
            rebuilt.append(block)
            continue

        hunk_body = normalized_hunks.get(block_index)
        if hunk_body is None:
            rebuilt.append(meta_header)
        elif pair_header:
            rebuilt.append(meta_header + pair_header + hunk_body)
        else:
            rebuilt.append(block)

    return b"".join(rebuilt)
