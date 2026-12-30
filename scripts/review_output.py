"""安全写入审阅导出文件（默认独占创建，显式允许时通过同目录临时文件原子替换）。"""

from __future__ import annotations

import os
from pathlib import Path
import stat
import tempfile


def _resolve_posix_target_mode(target_stat: os.stat_result | None) -> int | None:
    """
    在 POSIX 平台上计算原子替换临时文件应使用的权限位（保留既有权限或遵循当前 umask）。

    :param target_stat: 目标普通文件的 lstat 结果；目标尚不存在时为 None
    :returns: 目标文件权限位；Windows 平台返回 None
    """
    if os.name == "nt":
        return None
    if target_stat is not None:
        return stat.S_IMODE(target_stat.st_mode)
    current_umask = os.umask(0o022)
    os.umask(current_umask)
    return 0o666 & ~current_umask


def _safe_unlink(path: Path) -> None:
    """
    尽力清理残留文件或临时文件，避免清理异常掩盖原始错误。

    :param path: 待清理的文件路径
    """
    try:
        path.unlink(missing_ok=True)
    except OSError:
        pass


def write_output_file(destination: Path, data: bytes, *, overwrite: bool = False) -> Path:
    """
    将字节内容安全写入目标文件路径，返回规范化后的绝对路径。

    overwrite 为假时独占创建新文件，目标已存在时按目标类型给出准确报错；
    overwrite 为真时仅允许原子替换普通文件（拒绝符号链接、目录及特殊文件），
    在 POSIX 平台上保留原有权限或遵循当前 umask。

    :param destination: 目标输出文件路径
    :param data: 待写入的完整字节内容
    :param overwrite: 为真时允许原子替换已有的普通文件
    :returns: 规范化后的目标文件绝对路径
    """
    target = destination.expanduser().absolute()

    # 默认模式独占创建目标文件，避免误覆盖已有内容；仅在目标为已有普通文件时提示 --overwrite。
    if not overwrite:
        try:
            output = target.open("xb")
        except PermissionError as error:
            if target.is_dir():
                raise IsADirectoryError(f"Output path is a directory: '{target}'.") from error
            raise
        except FileExistsError as error:
            if target.is_symlink():
                raise FileExistsError(
                    f"Output path is an existing symbolic link: '{target}'. Choose a new regular file path."
                ) from error
            if target.is_dir():
                raise IsADirectoryError(f"Output path is a directory: '{target}'.") from error
            if target.exists() and not target.is_file():
                raise FileExistsError(
                    f"Output path is an existing non-regular file: '{target}'. Choose a new regular file path."
                ) from error
            raise FileExistsError(
                f"Output file already exists: '{target}'. Pass --overwrite to replace it, or choose a new path."
            ) from error
        try:
            with output:
                output.write(data)
        except BaseException:
            _safe_unlink(target)
            raise
        return target

    # 显式覆盖模式拒绝覆盖符号链接、目录及管道/套接字/设备等非普通文件，防止越界写入或损坏特殊节点。
    if target.is_symlink():
        raise ValueError(f"Refusing to overwrite symbolic link: '{target}'.")
    if target.is_dir():
        raise IsADirectoryError(f"Output path is a directory: '{target}'.")
    target_stat: os.stat_result | None = None
    try:
        target_stat = target.lstat()
    except FileNotFoundError:
        target_stat = None
    if target_stat is not None and not stat.S_ISREG(target_stat.st_mode):
        raise ValueError(f"Refusing to overwrite non-regular file: '{target}'.")

    # 先在同目录创建临时文件并完整写入，在 POSIX 平台恢复目标权限后再用 os.replace 原子替换。
    target_mode = _resolve_posix_target_mode(target_stat)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=target.parent,
            prefix=f".{target.name}.",
            suffix=".tmp",
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(data)
        if target_mode is not None:
            os.chmod(tmp_path, target_mode)
        os.replace(tmp_path, target)
    except BaseException:
        if tmp_path is not None:
            _safe_unlink(tmp_path)
        raise

    return target
