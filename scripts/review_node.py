"""检查网页查看器要求的 Node.js 版本。"""

from __future__ import annotations

import re
import shutil
import subprocess


def resolve_node(minimum: tuple[int, int]) -> str:
    """
    返回满足最低版本要求的 Node.js 路径。不可用时说明原因。
    """
    required = f"Node.js {minimum[0]}.{minimum[1]} or newer is required."
    node = shutil.which("node")
    if node is None:
        raise FileNotFoundError(required)

    # 用本机实际解析到的可执行文件检查版本。
    result = subprocess.run([node, "--version"], capture_output=True, text=True, check=False)
    version = result.stdout.strip()
    match = re.match(r"^v?(\d+)\.(\d+)", version)
    if result.returncode != 0 or match is None:
        raise ValueError(f"{required} Could not determine the installed version.")
    parsed = (int(match.group(1)), int(match.group(2)))
    if parsed < minimum:
        raise ValueError(f"{required} Found {version}.")

    return node
