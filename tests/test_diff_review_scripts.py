"""
diff-review Python 脚本端到端与边界测试套件。

覆盖 open_review、review_patch、review_after、open_vscode、
open_beyond_compare、review_node 及 Python 3.8 语法兼容性。
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
import warnings


# 仓库根目录与脚本目录绝对路径。
REPO_ROOT = Path(__file__).resolve().parent.parent

# 脚本目录加入导入路径以便直接校验模块契约。
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import open_beyond_compare  # noqa: E402
import open_review  # noqa: E402
import open_vscode  # noqa: E402
import review_after  # noqa: E402
import review_node  # noqa: E402
import review_patch  # noqa: E402


class DiffReviewScriptsTestCase(unittest.TestCase):
    """
    校验 diff-review Python 脚本的核心契约、跨平台边界与错误处理。
    """

    def setUp(self) -> None:
        """
        为每个测试用例创建隔离的临时工作目录。
        """
        self._temp_dir = tempfile.TemporaryDirectory(prefix="diff-review-test-")
        self.workspace = Path(self._temp_dir.name)
        self._cleanup_dirs: list[Path] = []

    def tearDown(self) -> None:
        """
        回收测试期间创建的临时目录与快照清单目录。
        """
        for extra_dir in self._cleanup_dirs:
            shutil.rmtree(extra_dir, ignore_errors=True)
        self._temp_dir.cleanup()

    def run_script(
        self,
        script_name: str,
        *args: str,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        """
        以子进程方式运行 scripts 目录下的脚本并返回执行结果。
        """
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPTS_DIR / script_name), *args],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )

    def test_python38_syntax_compatibility(self) -> None:
        """
        验证所有 scripts/*.py 与 tests/*.py 源码均符合 Python 3.8 语法要求。
        """
        python_files = sorted(SCRIPTS_DIR.glob("*.py")) + sorted((REPO_ROOT / "tests").glob("*.py"))
        self.assertGreater(len(python_files), 0)

        # 逐文件按 Python 3.8 语法树解析。
        for script_path in python_files:
            source = script_path.read_text(encoding="utf-8")
            ast.parse(source, filename=str(script_path), feature_version=(3, 8))

    def test_normalize_language_supports_all_10_languages_and_aliases(self) -> None:
        """
        验证 10 种规范语言代码、常见地区缩写与 BCP-47 单字符子标签归一化。
        """
        valid_cases = {
            "en": "en",
            "EN-US": "en",
            "en_GB": "en",
            "en-x-custom": "en",
            "zh": "zh-CN",
            "zh-CN": "zh-CN",
            "zh-CN-u-co-pinyin": "zh-CN",
            "zh_Hans_CN": "zh-CN",
            "zh-Hans-HK": "zh-CN",
            "zh-SG": "zh-CN",
            "zh-TW": "zh-TW",
            "zh-HK": "zh-TW",
            "zh-MO": "zh-TW",
            "zh-Hant": "zh-TW",
            "zh_Hant_TW": "zh-TW",
            "ja": "ja",
            "ja-JP": "ja",
            "jp": "ja",
            "ko": "ko",
            "ko-KR": "ko",
            "kr": "ko",
            "es": "es",
            "es-419": "es",
            "fr": "fr",
            "fr-CA": "fr",
            "de": "de",
            "de-AT": "de",
            "pt": "pt",
            "pt-BR": "pt",
            "ru": "ru",
            "ru-RU": "ru",
        }
        for raw, expected in valid_cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(open_review.normalize_language(raw), expected)

        # 非法或未支持的语言代码须显式抛出 ValueError。
        for invalid in ("", "   ", "xx", "it", "vi", "en-!!", "zh-CN;rm -rf /"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    open_review.normalize_language(invalid)

    def test_open_review_cli_rejects_incompatible_flags_and_exports_patch(self) -> None:
        """
        验证 open_review.py 拒绝互斥/不兼容参数，并能正确导出与校验补丁。
        """
        before = self.workspace / "before"
        after = self.workspace / "after"
        before.mkdir()
        after.mkdir()
        (before / "a.txt").write_bytes(b"old\n")
        (after / "a.txt").write_bytes(b"new\n")
        (after / "added.txt").write_bytes(b"extra\n")

        # 校验不兼容参数组合均以退出码 2 拒绝。
        invalid_invocations = (
            [str(before), str(after), "--patch-file", str(self.workspace / "p1.patch"), "--language", "ja"],
            [str(before), str(after), "--patch-file", str(self.workspace / "p2.patch"), "--title", "T"],
            [str(before), str(after), "--patch-file", str(self.workspace / "p3.patch"), "--diff-only"],
            [str(before), str(after), "--viewer", "beyond-compare", "--diff-only"],
            [str(before), str(after), "--viewer", "beyond-compare", "--language", "zh-CN"],
            [str(before), str(after), "--viewer", "difit", "--title", "T"],
            [str(before), str(after), "--viewer", "pierre-diffs", "--executable", str(before / "a.txt")],
            [str(before), str(before), "--patch-file", str(self.workspace / "p4.patch")],
            [str(before), str(after / "a.txt"), "--patch-file", str(self.workspace / "p5.patch")],
        )
        for cli_args in invalid_invocations:
            with self.subTest(cli_args=cli_args):
                proc = self.run_script("open_review.py", *cli_args)
                self.assertEqual(proc.returncode, 2)

        # 正常导出补丁并验证不会覆盖已有文件。
        patch_path = self.workspace / "review.patch"
        proc = self.run_script("open_review.py", str(before), str(after), "--patch-file", str(patch_path))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "generated")
        self.assertEqual(Path(payload["patch"]).resolve(), patch_path.resolve())
        patch_text = patch_path.read_text(encoding="utf-8")
        self.assertIn("a.txt", patch_text)
        self.assertIn("added.txt", patch_text)

        # 目标补丁已存在时应拒绝覆盖。
        overwrite_proc = self.run_script("open_review.py", str(before), str(after), "--patch-file", str(patch_path))
        self.assertEqual(overwrite_proc.returncode, 2)

        # 快照一致时返回 no-changes 且不创建补丁文件。
        same_dir = self.workspace / "same"
        shutil.copytree(before, same_dir)
        no_change_patch = self.workspace / "none.patch"
        same_proc = self.run_script("open_review.py", str(before), str(same_dir), "--patch-file", str(no_change_patch))
        self.assertEqual(same_proc.returncode, 0, same_proc.stderr)
        self.assertEqual(json.loads(same_proc.stdout)["status"], "no-changes")
        self.assertFalse(no_change_patch.exists())

    def test_open_comparison_filters_auto_selection_candidates_by_features(self) -> None:
        """
        验证省略 --viewer 自动选择查看器时，仅候选支持所请求特性的查看器。
        """
        left = self.workspace / "left.txt"
        right = self.workspace / "right.txt"
        left.write_bytes(b"a\n")
        right.write_bytes(b"b\n")

        observed: list[tuple[str, ...]] = []

        def fake_select(candidates: tuple[str, ...]) -> tuple[str, str]:
            """记录本次自动选择的候选列表并中止后续启动。"""
            observed.append(candidates)
            raise ValueError("stop")

        # 分别测试 Pierre 专属特性、带标题以及无特殊参数三种情况。
        with patch("open_review.select_viewer", side_effect=fake_select):
            cases = (
                {"require_pierre": True},
                {"language": "zh-CN"},
                {"original_path": self.workspace / "orig.txt"},
                {"include_full_files": False},
                {"title": "Release review"},
                {},
            )
            for kwargs in cases:
                with self.assertRaises(ValueError):
                    open_review.open_comparison(None, None, left, right, **kwargs)

        self.assertEqual(
            observed,
            [
                ("pierre-diffs",),
                ("pierre-diffs",),
                ("pierre-diffs",),
                ("pierre-diffs",),
                ("pierre-diffs", "beyond-compare", "vscode"),
                open_review.VIEWER_ORDER,
            ],
        )

    def test_review_patch_missing_git_cross_drive_stripping_and_quoting(self) -> None:
        """
        验证 review_patch 在缺少 Git、Windows 跨盘根路径和控制字符转义下的行为。
        """
        # 缺少 Git 时返回明确错误信息。
        with patch("review_patch.shutil.which", return_value=None):
            with self.assertRaisesRegex(FileNotFoundError, "Git is required"):
                review_patch.create_patch(self.workspace / "a", self.workspace / "b")

        # Windows 跨盘根目录路径不应产生双斜杠，能够正确剥离盘符根。
        sample_patch = (
            b'diff --git "a/\\tC:/a.txt" "b/\\tD:/b.txt"\n'
            b'--- "a/\\tC:/a.txt"\n'
            b'+++ "b/\\tD:/b.txt"\n'
            b"@@ -1 +1 @@\n-old\n+new\n"
        )
        stripped = review_patch.strip_snapshot_roots(sample_patch, ("C:/a.txt", "D:/b.txt"), False)
        self.assertIn(b'diff --git "a/a.txt" "b/b.txt"', stripped)
        self.assertNotIn(b"C:/", stripped)
        self.assertNotIn(b"D:/", stripped)

        # 控制字符按 Git C-quoting 转义，非 ASCII UTF-8 保持原样。
        self.assertEqual(
            review_patch.git_escape_path('dir\x07/\x01"中文"'),
            'dir\\a/\\001\\"中文\\"'.encode("utf-8"),
        )

    def test_review_patch_isolates_git_config_attributes_env_and_dash_filename(self) -> None:
        """
        验证 review_patch 隔离 .gitattributes、diff.suppressBlankEmpty、GIT_WORK_TREE 与 '-' 文件名。
        """
        # 构造带 .gitattributes 的目录与 CRLF/空行上下文文件。
        (self.workspace / ".gitattributes").write_text("* text=auto eol=lf\n", encoding="utf-8")
        left = self.workspace / "left.txt"
        right = self.workspace / "right.txt"
        left.write_bytes(b"line1\r\n\r\nline3\r\n")
        right.write_bytes(b"line1\r\n\r\nline3-changed\r\n")

        polluted_env = {
            "GIT_WORK_TREE": str(self.workspace),
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "diff.suppressBlankEmpty",
            "GIT_CONFIG_VALUE_0": "true",
        }
        with patch.dict(os.environ, polluted_env):
            patch_bytes = review_patch.create_patch(left, right)

        self.assertIn(b"\r\n \r\n", patch_bytes)
        self.assertIn(b"-line3\r\n", patch_bytes)
        self.assertIn(b"+line3-changed\r\n", patch_bytes)

        # 文件名恰好为 "-" 时仍按文件内容比较，不被当作标准输入。
        dash_file = self.workspace / "-"
        other_file = self.workspace / "other.txt"
        dash_file.write_bytes(b"from-dash\n")
        other_file.write_bytes(b"from-other\n")
        dash_patch = review_patch.create_patch(dash_file, other_file)
        self.assertIn(b"-from-dash\n", dash_patch)
        self.assertIn(b"+from-other\n", dash_patch)

    def test_review_after_record_check_manifest_validation_and_case_rename(self) -> None:
        """
        验证 review_after.py 的目录记录/检查、损坏清单拦截以及单文件大小写重命名检测。
        """
        after_dir = self.workspace / "after"
        after_dir.mkdir()
        (after_dir / "keep.txt").write_bytes(b"same\n")
        (after_dir / "edit.txt").write_bytes(b"v1\n")

        # 通过真实 CLI 记录并核对无变更状态。
        record_proc = self.run_script("review_after.py", "record", str(after_dir))
        self.assertEqual(record_proc.returncode, 0, record_proc.stderr)
        manifest = Path(record_proc.stdout.strip())
        self._cleanup_dirs.append(manifest.parent)

        unchanged_proc = self.run_script("review_after.py", "check", str(manifest))
        self.assertEqual(unchanged_proc.returncode, 0, unchanged_proc.stderr)
        self.assertEqual(json.loads(unchanged_proc.stdout), {"status": "unchanged"})

        # 修改、新增并删除文件后，应准确返回变更分类与补丁文件。
        (after_dir / "edit.txt").write_bytes(b"v2\n")
        (after_dir / "new.txt").write_bytes(b"added\n")
        (after_dir / "keep.txt").unlink()
        changed_proc = self.run_script("review_after.py", "check", str(manifest))
        self.assertEqual(changed_proc.returncode, 0, changed_proc.stderr)
        changed = json.loads(changed_proc.stdout)
        self.assertEqual(changed["status"], "changed")
        self.assertEqual(changed["added"], ["new.txt"])
        self.assertEqual(changed["removed"], ["keep.txt"])
        self.assertEqual(changed["modified"], ["edit.txt"])
        self.assertTrue(Path(changed["patch"]).is_file())

        # 损坏或非对象结构的清单 JSON 应以退出码 2 报错，而非未捕获异常。
        for bad_json in ("{}", "[]", '{"after": 123, "is_directory": false, "hashes": {}}'):
            bad_manifest = self.workspace / "bad-manifest.json"
            bad_manifest.write_text(bad_json, encoding="utf-8")
            bad_proc = self.run_script("review_after.py", "check", str(bad_manifest))
            self.assertEqual(bad_proc.returncode, 2)

        # 在大小写不敏感文件系统（Windows/macOS）上验证单文件仅改大小写的重命名检测。
        if sys.platform in ("win32", "darwin"):
            single = self.workspace / "CaseFile.txt"
            single.write_bytes(b"same-content\n")
            single_manifest = review_after.record_after(single)
            self._cleanup_dirs.append(single_manifest.parent)
            single.rename(self.workspace / "casefile.txt")
            single_result = review_after.check_after(single_manifest)
            self.assertEqual(single_result["status"], "changed")
            self.assertEqual(single_result["added"], ["casefile.txt"])
            self.assertEqual(single_result["removed"], ["CaseFile.txt"])

    def test_open_vscode_no_changes_readonly_cleanup_and_macos_wrapper(self) -> None:
        """
        验证 open_vscode 的空差异返回、只读临时目录无警告回收以及 macOS 包装脚本错误处理。
        """
        left_dir = self.workspace / "v_left"
        right_dir = self.workspace / "v_right"
        left_dir.mkdir()
        right_dir.mkdir()
        (left_dir / "same.txt").write_bytes(b"identical\n")
        (right_dir / "same.txt").write_bytes(b"identical\n")

        # 两个目录一致时返回 no-changes。
        self.assertEqual(open_vscode.open_comparison("code", left_dir, right_dir), {"status": "no-changes"})

        # 只读文件和目录在清理时不应触发 DeprecationWarning 且能完全回收。
        ro_dir = self.workspace / "ro_launch"
        nested = ro_dir / "extension"
        nested.mkdir(parents=True)
        ro_file = nested / "extension.js"
        ro_file.write_text("module.exports = {};\n", encoding="utf-8")
        os.chmod(ro_file, stat.S_IRUSR)
        if os.name != "nt":
            os.chmod(nested, stat.S_IRUSR | stat.S_IXUSR)

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", DeprecationWarning)
            open_vscode.remove_review_files(ro_dir)
        self.assertFalse(ro_dir.exists())
        warning_details = [f"{w.category.__name__}: {w.message}" for w in caught]
        self.assertEqual(warning_details, [], f"Unexpected deprecation warnings: {warning_details}")

        # macOS 上位于普通 bin/ 下的 #! 包装脚本应报清晰错误而非原始 '/Info.plist'。
        fake_bin = self.workspace / "usr" / "local" / "bin"
        fake_bin.mkdir(parents=True)
        wrapper = fake_bin / "code"
        wrapper.write_text("#!/bin/sh\necho code\n", encoding="utf-8")
        posix_os = types.SimpleNamespace(name="posix")
        with patch.object(open_vscode, "os", posix_os):
            with patch.object(open_vscode, "sys", types.SimpleNamespace(platform="darwin")):
                with self.assertRaisesRegex(FileNotFoundError, "native VS Code executable was not found"):
                    open_vscode.resolve_native_executable(str(wrapper))

    def test_empty_program_files_env_and_review_node_validation(self) -> None:
        """
        验证空 ProgramFiles* 环境变量不会误查当前目录，以及 review_node 对非法版本串的处理。
        """
        # 空环境变量与无效 PATH 下，桌面查看器查找不应误命中当前工作目录。
        clean_env = {"ProgramW6432": "", "ProgramFiles": "", "ProgramFiles(x86)": "", "LOCALAPPDATA": ""}
        fake_nt_os = types.SimpleNamespace(name="nt", environ=clean_env)
        with patch.object(open_beyond_compare, "os", fake_nt_os):
            with patch("open_beyond_compare.shutil.which", return_value=None):
                with self.assertRaises(FileNotFoundError):
                    open_beyond_compare.resolve_executable(None)

        with patch.object(open_vscode, "os", fake_nt_os):
            with patch("open_vscode.shutil.which", return_value=None):
                with self.assertRaises(FileNotFoundError):
                    open_vscode.resolve_executable(None)

        # review_node 对缺少次版本号、非数字及低版本均给出清晰提示。
        for bad_version in ("", "v22", "not-a-version"):
            fake_proc = subprocess.CompletedProcess(["node", "--version"], 0, stdout=f"{bad_version}\n", stderr="")
            with patch("review_node.shutil.which", return_value="node"):
                with patch("review_node.subprocess.run", return_value=fake_proc):
                    with self.assertRaisesRegex(ValueError, "Could not determine the installed version"):
                        review_node.resolve_node((22, 0))

        old_proc = subprocess.CompletedProcess(["node", "--version"], 0, stdout="v20.19.0\n", stderr="")
        with patch("review_node.shutil.which", return_value="node"):
            with patch("review_node.subprocess.run", return_value=old_proc):
                with self.assertRaisesRegex(ValueError, "Found v20.19.0"):
                    review_node.resolve_node((22, 0))


if __name__ == "__main__":
    unittest.main()
