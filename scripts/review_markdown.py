"""将 Git 差异补丁转换为按文件分节的 Markdown 审阅文档。"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
from typing import List, Optional, Tuple


# 识别 Git C 风格引号路径中的单字符控制转义。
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

# 控制字符到单字母转义序列的映射，与 Git C 风格引号转义保持一致。
CONTROL_CHAR_ESCAPES = {
    0x07: "\\a",
    0x08: "\\b",
    0x09: "\\t",
    0x0A: "\\n",
    0x0B: "\\v",
    0x0C: "\\f",
    0x0D: "\\r",
}

# 匹配文件正文或路径中连续的反引号序列，用于计算动态围栏与行内代码长度。
BACKTICK_RUN_PATTERN = re.compile(r"`+")

# 判断统一差异头部路径是否需要保留双引号（含空白、引号、反斜杠或控制字符时保留）。
UNSAFE_HEADER_PATH_PATTERN = re.compile(r'[\s"\\\x00-\x1f\x7f]')


@dataclass(frozen=True)
class FileDiffSection:
    """
    表示单个变更文件在 Markdown 审阅文档中的解析结果与渲染数据。
    """

    # 变更前的相对路径（新增文件与 new_path 相同）
    old_path: str

    # 变更后的相对路径（删除文件与 old_path 相同）
    new_path: str

    # 文件变更状态标签（例如 Modified、Added、Renamed, binary）
    status: str

    # 变更前文件模式（无模式变更时为空字符串）
    old_mode: str

    # 变更后文件模式（无模式变更时为空字符串）
    new_mode: str

    # 是否为新增文件
    is_added: bool

    # 是否为删除文件
    is_deleted: bool

    # 是否为重命名文件
    is_renamed: bool

    # 是否为二进制文件变更
    is_binary: bool

    # hunk 内实际新增行数
    additions: int

    # hunk 内实际删除行数
    deletions: int

    # 清爽统一差异正文行列表（从 --- / +++ / @@ 起；无文本差异时为空列表）
    diff_lines: Tuple[str, ...]


def unescape_git_path(raw: bytes) -> str:
    """
    还原 Git 补丁头中的路径字符串（兼容 C 风格双引号转义与非 ASCII 原始字节）。

    :param raw: 补丁头中提取的原始路径字节串
    :returns: 解码并反转义后的路径文本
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
                    if all(0x30 <= b <= 0x37 for b in octal_slice):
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

    :param path_text: 反转义后的路径文本
    :param prefix: 预期移除的前缀（例如 "a/" 或 "b/"）
    :returns: 去掉前缀后的相对路径
    """
    if path_text.startswith(prefix):
        return path_text[len(prefix):]
    return path_text


def read_git_header_token(line: bytes, start: int) -> Tuple[bytes, int]:
    """
    从 diff --git 头部行中读取单个路径标记，支持带转义的双引号路径。

    :param line: diff --git 行的原始字节串
    :param start: 当前读取起始字节偏移
    :returns: (提取的路径字节串, 下一个可读偏移位置)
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

    :param line: 以 b"diff --git " 开头的原始字节行
    :returns: (旧路径, 新路径)
    """
    rest = line[len(b"diff --git "):]
    left_raw, next_pos = read_git_header_token(rest, 0)
    right_raw, _ = read_git_header_token(rest, next_pos)
    old_path = strip_git_prefix(unescape_git_path(left_raw), "a/")
    new_path = strip_git_prefix(unescape_git_path(right_raw), "b/")
    return old_path, new_path


def escape_control_chars(text: str, *, escape_quotes_and_backslash: bool = False) -> str:
    """
    将文本中的 ASCII 控制字符按 Git C 风格转义为可见序列，避免输出不可见控制字节。

    :param text: 待转义的原始路径或文本
    :param escape_quotes_and_backslash: 为真时一并转义反斜杠与双引号
    :returns: 转义后的可见单行文本
    """
    escaped: List[str] = []
    for char in text:
        code = ord(char)
        if escape_quotes_and_backslash and char == "\\":
            escaped.append("\\\\")
        elif escape_quotes_and_backslash and char == '"':
            escaped.append('\\"')
        elif code in CONTROL_CHAR_ESCAPES:
            escaped.append(CONTROL_CHAR_ESCAPES[code])
        elif code < 0x20 or code == 0x7F:
            escaped.append(f"\\{code:03o}")
        else:
            escaped.append(char)
    return "".join(escaped)


def format_diff_header_path(prefix: str, path_text: str) -> str:
    """
    格式化统一差异中的 --- 或 +++ 路径，普通路径省略冗余双引号。

    :param prefix: 路径前缀（"a/" 或 "b/"）
    :param path_text: 相对路径文本
    :returns: 可安全写入 unified diff 头的路径字符串
    """
    combined = f"{prefix}{path_text}"
    if UNSAFE_HEADER_PATH_PATTERN.search(combined) is None:
        return combined

    # 含空白、引号、反斜杠或控制字符时以双引号转义，避免解析歧义或输出原始控制字节。
    escaped = escape_control_chars(combined, escape_quotes_and_backslash=True)
    return f'"{escaped}"'


def split_raw_lines(data: bytes) -> List[bytes]:
    """
    按 LF 或 CRLF 拆分补丁字节流，保留正文内部单独的 CR 字符不被误拆。

    :param data: 原始补丁字节块
    :returns: 去掉行尾换行符的字节行列表
    """
    if not data:
        return []
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    result: List[bytes] = []
    for line in lines:
        if line.endswith(b"\r"):
            result.append(line[:-1])
        else:
            result.append(line)
    return result


def parse_patch_block(block: bytes) -> Optional[FileDiffSection]:
    """
    解析单个文件的 Git 补丁块并生成结构化审阅节。

    :param block: 以 b"diff --git " 开头的单文件补丁字节块
    :returns: 解析后的 FileDiffSection；空块返回 None
    """
    lines = split_raw_lines(block)
    if not lines or not lines[0].startswith(b"diff --git "):
        return None

    old_path, new_path = parse_diff_git_line(lines[0])
    old_mode = ""
    new_mode = ""
    is_added = False
    is_deleted = False
    is_renamed = False
    is_binary = False
    minus_header: Optional[str] = None
    plus_header: Optional[str] = None
    hunk_lines: List[str] = []
    additions = 0
    deletions = 0
    in_hunks = False

    # 顺序扫描文件元信息头与后续 hunk 变更行，避免把 +++ / --- 误计为增删行。
    for raw_line in lines[1:]:
        if not in_hunks:
            if raw_line.startswith(b"@@ "):
                in_hunks = True
                hunk_lines.append(raw_line.decode("utf-8", errors="replace"))
                continue
            if raw_line.startswith(b"new file mode "):
                is_added = True
                new_mode = raw_line[len(b"new file mode "):].decode("ascii", errors="replace").strip()
                continue
            if raw_line.startswith(b"deleted file mode "):
                is_deleted = True
                old_mode = raw_line[len(b"deleted file mode "):].decode("ascii", errors="replace").strip()
                continue
            if raw_line.startswith(b"old mode "):
                old_mode = raw_line[len(b"old mode "):].decode("ascii", errors="replace").strip()
                continue
            if raw_line.startswith(b"new mode "):
                new_mode = raw_line[len(b"new mode "):].decode("ascii", errors="replace").strip()
                continue
            if raw_line.startswith(b"rename from "):
                is_renamed = True
                old_path = unescape_git_path(raw_line[len(b"rename from "):])
                continue
            if raw_line.startswith(b"rename to "):
                is_renamed = True
                new_path = unescape_git_path(raw_line[len(b"rename to "):])
                continue
            if raw_line.startswith(b"Binary files ") or raw_line == b"GIT binary patch":
                is_binary = True
                continue
            if raw_line.startswith(b"--- "):
                target = raw_line[len(b"--- "):]
                if not target.startswith(b'"'):
                    target = target.rstrip(b"\t")
                if target == b"/dev/null":
                    minus_header = "--- /dev/null"
                else:
                    parsed = strip_git_prefix(unescape_git_path(target), "a/")
                    minus_header = f"--- {format_diff_header_path('a/', parsed)}"
                continue
            if raw_line.startswith(b"+++ "):
                target = raw_line[len(b"+++ "):]
                if not target.startswith(b'"'):
                    target = target.rstrip(b"\t")
                if target == b"/dev/null":
                    plus_header = "+++ /dev/null"
                else:
                    parsed = strip_git_prefix(unescape_git_path(target), "b/")
                    plus_header = f"+++ {format_diff_header_path('b/', parsed)}"
                continue
        else:
            decoded_line = raw_line.decode("utf-8", errors="replace")
            hunk_lines.append(decoded_line)
            if decoded_line.startswith("@@ "):
                continue
            if decoded_line.startswith("\\ "):
                continue
            if decoded_line.startswith("+"):
                additions += 1
            elif decoded_line.startswith("-"):
                deletions += 1

    # 按状态优先级计算文件变更标签，避免嵌套括号。
    if is_added:
        base_status = "Added"
    elif is_deleted:
        base_status = "Deleted"
    elif is_renamed:
        base_status = "Renamed"
    elif not hunk_lines and not is_binary and old_mode and new_mode and old_mode != new_mode:
        base_status = "Mode changed"
    else:
        base_status = "Modified"

    status = f"{base_status}, binary" if is_binary else base_status

    # 仅在存在真实文本 hunk 时拼装清爽统一差异块（--- / +++ / @@ 起）。
    diff_lines: List[str] = []
    if hunk_lines:
        if minus_header is None:
            minus_header = "--- /dev/null" if is_added else f"--- {format_diff_header_path('a/', old_path)}"
        if plus_header is None:
            plus_header = "+++ /dev/null" if is_deleted else f"+++ {format_diff_header_path('b/', new_path)}"
        diff_lines.append(minus_header)
        diff_lines.append(plus_header)
        diff_lines.extend(hunk_lines)

    return FileDiffSection(
        old_path=old_path,
        new_path=new_path,
        status=status,
        old_mode=old_mode,
        new_mode=new_mode,
        is_added=is_added,
        is_deleted=is_deleted,
        is_renamed=is_renamed,
        is_binary=is_binary,
        additions=additions,
        deletions=deletions,
        diff_lines=tuple(diff_lines),
    )


def parse_patch(patch: bytes) -> List[FileDiffSection]:
    """
    将完整的 Git 补丁字节流解析为按文件顺序排列的审阅节列表。

    :param patch: review_patch.create_patch 返回的原始补丁字节串
    :returns: 解析得到的文件审阅节列表
    """
    if not patch:
        return []
    blocks = re.split(rb"(?m)(?=^diff --git )", patch)
    sections: List[FileDiffSection] = []
    for block in blocks:
        section = parse_patch_block(block)
        if section is not None:
            sections.append(section)
    return sections


def sanitize_single_line(text: str) -> str:
    """
    将路径或标题中的全部 ASCII 控制字符转义为安全单行显示文本，避免破坏 Markdown 标题与表格。

    :param text: 原始文本
    :returns: 单行安全文本
    """
    return escape_control_chars(text, escape_quotes_and_backslash=False)


def format_inline_code(text: str, *, escape_table_pipe: bool = False) -> str:
    """
    按 CommonMark 规范用动态长度反引号包裹行内代码，并按需转义 GFM 表格竖线。

    :param text: 待包裹的原始代码或路径文本
    :param escape_table_pipe: 为真时将竖线转义为 \\|，避免在 Markdown 表格中断列
    :returns: 格式化后的行内代码片段
    """
    safe = sanitize_single_line(text)
    if escape_table_pipe:
        safe = safe.replace("|", "\\|")
    runs = [len(match) for match in BACKTICK_RUN_PATTERN.findall(safe)]
    fence = "`" * (max(runs) + 1 if runs else 1)
    needs_padding = (
        safe.startswith("`") or
        safe.endswith("`") or
        (len(safe) >= 2 and safe.startswith(" ") and safe.endswith(" ") and safe.strip() != "")
    )
    if needs_padding:
        return f"{fence} {safe} {fence}"
    return f"{fence}{safe}{fence}"


def format_section_path(section: FileDiffSection, *, escape_table_pipe: bool = False) -> str:
    """
    生成用于摘要表或文件二级标题的路径展示文本。

    :param section: 单文件审阅节
    :param escape_table_pipe: 是否在表格单元格内转义竖线
    :returns: 格式化后的路径展示 Markdown
    """
    if section.is_renamed or (not section.is_added and not section.is_deleted and section.old_path != section.new_path):
        left = format_inline_code(section.old_path, escape_table_pipe=escape_table_pipe)
        right = format_inline_code(section.new_path, escape_table_pipe=escape_table_pipe)
        return f"{left} -> {right}"
    display_path = section.old_path if section.is_deleted else section.new_path
    return format_inline_code(display_path, escape_table_pipe=escape_table_pipe)


def format_changes_cell(section: FileDiffSection) -> str:
    """
    生成摘要表中单文件的变更量列文案。

    :param section: 单文件审阅节
    :returns: 变更统计单元格文本
    """
    if section.is_binary:
        return "Binary"
    if not section.diff_lines:
        if section.old_mode and section.new_mode and section.old_mode != section.new_mode:
            return f"`{section.old_mode}` -> `{section.new_mode}`"
        return "`+0` / `-0`"
    return f"`+{section.additions}` / `-{section.deletions}`"


def choose_code_fence(lines: Tuple[str, ...]) -> str:
    """
    计算不会与差异正文内部反引号冲突的围栏标记（至少 3 个反引号）。

    :param lines: 将写入围栏代码块的正文行
    :returns: 安全围栏字符串（例如 "```" 或 "````"）
    """
    max_run = 0
    for line in lines:
        for match in BACKTICK_RUN_PATTERN.findall(line):
            if len(match) > max_run:
                max_run = len(match)
    return "`" * max(3, max_run + 1)


def describe_non_hunk_change(section: FileDiffSection) -> str:
    """
    为没有文本 hunk 的变更（二进制、空文件、纯改名）生成直白单行说明。

    :param section: 无文本 diff_lines 的文件审阅节
    :returns: 说明文字（纯权限变更返回空字符串，由模式行单独说明）
    """
    if section.is_binary:
        if section.is_added:
            return "Binary file added."
        if section.is_deleted:
            return "Binary file deleted."
        if section.is_renamed:
            return "Binary file renamed."
        return "Binary file changed."
    if section.is_added:
        return "Empty file added."
    if section.is_deleted:
        return "Empty file deleted."
    if section.is_renamed:
        return "Renamed without content changes."
    return ""


def render_markdown_review(patch: bytes, title: str = "") -> Tuple[str, dict]:
    """
    将 Git 补丁字节流渲染为符合 GFM 与 markdownlint 规范的审阅 Markdown 及统计摘要。

    :param patch: review_patch.create_patch 生成的补丁字节流
    :param title: 可选审阅标题（省略时使用 "Diff Review"）
    :returns: (完整 Markdown 文本, 包含 files / additions / deletions 的统计字典)
    """
    sections = parse_patch(patch)
    total_additions = sum(section.additions for section in sections)
    total_deletions = sum(section.deletions for section in sections)
    heading = " ".join(title.split()) or "Diff Review"

    # 输出文档一级标题、变更总览与文件摘要表。
    blocks: List[str] = [
        f"# {heading}",
        f"- **Changed files**: {len(sections)} (`+{total_additions}` / `-{total_deletions}`)",
        "## Summary",
    ]
    table_lines = [
        "| File | Status | Changes |",
        "| --- | --- | --- |",
    ]
    for section in sections:
        path_cell = format_section_path(section, escape_table_pipe=True)
        changes_cell = format_changes_cell(section)
        table_lines.append(f"| {path_cell} | {section.status} | {changes_cell} |")
    blocks.append("\n".join(table_lines))

    # 逐文件输出二级标题、可选权限变更说明及动态围栏 diff 代码块。
    for section in sections:
        section_path = format_section_path(section, escape_table_pipe=False)
        blocks.append(f"## {section_path} ({section.status})")

        has_mode_change = bool(
            not section.is_added and
            not section.is_deleted and
            section.old_mode and
            section.new_mode and
            section.old_mode != section.new_mode
        )
        if has_mode_change:
            blocks.append(f"File mode changed: `{section.old_mode}` -> `{section.new_mode}`.")

        if section.diff_lines:
            fence = choose_code_fence(section.diff_lines)
            code_body = "\n".join(section.diff_lines)
            blocks.append(f"{fence}diff\n{code_body}\n{fence}")
        else:
            note = describe_non_hunk_change(section)
            if note:
                blocks.append(note)

    markdown_text = "\n\n".join(blocks) + "\n"
    stats = {
        "files": len(sections),
        "additions": total_additions,
        "deletions": total_deletions,
    }
    return markdown_text, stats


def export_markdown(patch: bytes, destination: Path, title: str = "") -> dict:
    """
    将 Git 补丁转换为 Markdown 审阅文档并独占写入目标路径。

    :param patch: 非空 Git 补丁字节流
    :param destination: 目标 Markdown 文件路径（必须尚不存在）
    :param title: 可选审阅标题
    :returns: 包含 status、markdown 路径及统计数字的字典
    """
    markdown_text, stats = render_markdown_review(patch, title=title)
    destination = destination.expanduser().absolute()
    output = destination.open("xb")
    try:
        with output:
            output.write(markdown_text.encode("utf-8"))
    except OSError:
        destination.unlink(missing_ok=True)
        raise
    return {
        "status": "generated",
        "markdown": str(destination),
        **stats,
    }
