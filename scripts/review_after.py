"""记录审阅提案的 After 快照，检查保存后的文件改动。"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from shutil import copyfile, rmtree
from tempfile import mkdtemp, TemporaryDirectory

from review_patch import create_patch


def resolve_actual_filename(path: Path) -> str:
    """
    返回单个文件在父目录中的真实磁盘文件名，以在 Windows 和 macOS 上识别仅改大小写的重命名。
    """
    try:
        with os.scandir(path.parent) as entries:
            entry_list = list(entries)
    except OSError:
        return path.name

    # 文件名拼写完全一致时直接返回，避免受同目录硬链接干扰。
    for entry in entry_list:
        if entry.name == path.name:
            return entry.name

    # 拼写不同但忽略大小写一致且指向同一文件时，返回磁盘上的实际拼写。
    target_folded = path.name.casefold()
    for entry in entry_list:
        if entry.name.casefold() != target_folded:
            continue
        try:
            if os.path.samefile(entry.path, path):
                return entry.name
        except OSError:
            continue
    return path.name


def list_files(snapshot: Path, is_directory: bool) -> dict[str, Path]:
    """
    按区分大小写的相对路径列出快照文件。快照已删除时返回空表。
    """
    if snapshot.is_symlink() and not snapshot.exists():
        raise ValueError(f"Broken symbolic link in After snapshot: {snapshot}")
    if not snapshot.exists():
        return {}
    if is_directory and snapshot.is_dir():
        files = {}
        for path in snapshot.rglob("*"):
            if path.is_symlink() and not path.exists():
                raise ValueError(f"Broken symbolic link in After snapshot: {path}")
            if path.is_file():
                files[path.relative_to(snapshot).as_posix()] = path
        return files
    if not is_directory and snapshot.is_file():
        # 从父目录条目读取磁盘真实拼写，兼容 Windows（NTFS）与 macOS（APFS/HFS+）。
        actual_name = resolve_actual_filename(snapshot)
        return {actual_name: snapshot.parent / actual_name}
    raise ValueError(f"The After snapshot changed file type: {snapshot}")


def hash_file(path: Path) -> str:
    """
    返回文件原始字节的 SHA-256 摘要。
    """
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def copy_snapshot_file(source: Path, root: Path, name: str) -> Path:
    """
    将文件复制到快照根目录下的相对路径，并返回副本路径。
    """
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    copyfile(source, target)
    return target


def record_after(after: Path) -> Path:
    """
    保存本轮提案的 After 内容，返回供后续检查使用的清单路径。
    """
    after = after.expanduser().resolve(strict=True)
    is_directory = after.is_dir()
    files = list_files(after, is_directory)
    review = Path(mkdtemp(prefix="diff-review-after-")).resolve()

    # 从副本计算摘要，使摘要始终对应生成差异时使用的内容；写入失败时清理临时目录。
    try:
        hashes = {}
        for name, path in files.items():
            copy = copy_snapshot_file(path, review / "shown", name)
            hashes[name] = hash_file(copy)

        manifest = review / "manifest.json"
        state = {"after": str(after), "is_directory": is_directory, "hashes": hashes}
        manifest.write_text(json.dumps(state), encoding="utf-8")
        return manifest
    except BaseException:
        rmtree(review, ignore_errors=True)
        raise


def check_after(manifest: Path) -> dict:
    """
    对照清单检查当前 After，返回变更清单和补丁路径。内容一致时跳过补丁生成。
    """
    # 校验清单结构，避免损坏或格式错误的 JSON 抛出未捕获异常。
    state = json.loads(manifest.read_text(encoding="utf-8"))
    if (
        not isinstance(state, dict) or
        not isinstance(state.get("after"), str) or
        not isinstance(state.get("is_directory"), bool) or
        not isinstance(state.get("hashes"), dict) or
        not all(isinstance(k, str) and isinstance(v, str) for k, v in state["hashes"].items())
    ):
        raise ValueError(f"Invalid review manifest: {manifest}")

    # 路径用原始拼写作键，用于识别仅修改文件名大小写的情况。
    baseline = state["hashes"]
    current = list_files(Path(state["after"]), state["is_directory"])
    added = sorted(current.keys() - baseline.keys())
    removed = sorted(baseline.keys() - current.keys())
    modified = [
        name for name in sorted(baseline.keys() & current.keys())
        if hash_file(current[name]) != baseline[name]
    ]
    if not (added or removed or modified):
        return {"status": "unchanged"}

    # 只将发生变化的文件交给 Git，两侧保留同一相对目录结构。
    with TemporaryDirectory(prefix="diff-review-after-patch-") as temporary:
        old = Path(temporary) / "shown"
        new = Path(temporary) / "edited"
        old.mkdir()
        new.mkdir()
        for name in removed + modified:
            copy_snapshot_file(manifest.parent / "shown" / name, old, name)
        for name in added + modified:
            copy_snapshot_file(current[name], new, name)
        patch = create_patch(old, new)

    patch_path = manifest.with_name("after-edits.diff")
    patch_path.write_bytes(patch)
    return {
        "status": "changed",
        "added": added,
        "removed": removed,
        "modified": modified,
        "patch": str(patch_path),
    }


def main() -> None:
    """
    执行快照记录或检查命令，并向调用方输出清单路径或 JSON 结果。
    """
    parser = argparse.ArgumentParser(description="Record an After review snapshot or check it for edits.")
    parser.add_argument("action", choices=("record", "check"), help="Record After or check it against a manifest")
    parser.add_argument("path", type=Path, help="After path to record, or manifest path to check")
    args = parser.parse_args()

    try:
        if args.action == "record":
            print(record_after(args.path))
        else:
            print(json.dumps(check_after(args.path.expanduser().resolve(strict=True))))
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
