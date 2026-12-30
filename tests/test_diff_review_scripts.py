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
import open_difit  # noqa: E402
import open_review  # noqa: E402
import open_vscode  # noqa: E402
import review_after  # noqa: E402
import review_markdown  # noqa: E402
import review_node  # noqa: E402
import review_output  # noqa: E402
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

    def test_new_flags_validation_auto_selection_and_output_path_guards(self) -> None:
        """
        验证 --no-open、--output、--wait、--markdown-file 的参数校验、自动查看器筛选与输出路径防护。
        """
        before = self.workspace / "before_dir"
        after = self.workspace / "after_dir"
        before.mkdir()
        after.mkdir()
        (before / "a.txt").write_bytes(b"old\n")
        (after / "a.txt").write_bytes(b"new\n")

        # 全部不兼容或互斥参数组合均应以退出码 2 明确拒绝。
        invalid_invocations = (
            [str(before), str(after), "--markdown-file", str(self.workspace / "m1.md"), "--patch-file", str(self.workspace / "p.patch")],
            [str(before), str(after), "--markdown-file", str(self.workspace / "m2.md"), "--viewer", "pierre-diffs"],
            [str(before), str(after), "--markdown-file", str(self.workspace / "m3.md"), "--wait"],
            [str(before), str(after), "--markdown-file", str(self.workspace / "m4.md"), "--no-open"],
            [str(before), str(after), "--markdown-file", str(self.workspace / "m5.md"), "--output", str(self.workspace / "o.html")],
            [str(before), str(after), "--markdown-file", str(self.workspace / "m6.md"), "--language", "zh-CN"],
            [str(before), str(after), "--markdown-file", str(self.workspace / "m7.md"), "--executable", str(before / "a.txt")],
            [str(before), str(after), "--patch-file", str(self.workspace / "p1.patch"), "--wait"],
            [str(before), str(after), "--patch-file", str(self.workspace / "p2.patch"), "--no-open"],
            [str(before), str(after), "--patch-file", str(self.workspace / "p3.patch"), "--output", str(self.workspace / "o.html")],
            [str(before), str(after), "--viewer", "pierre-diffs", "--wait"],
            [str(before), str(after), "--wait", "--no-open"],
            [str(before), str(after), "--wait", "--output", str(self.workspace / "o.html")],
            [str(before), str(after), "--wait", "--language", "zh-CN"],
            [str(before), str(after), "--viewer", "beyond-compare", "--no-open"],
            [str(before), str(after), "--viewer", "vscode", "--output", str(self.workspace / "o.html")],
            [str(before), str(after), "--viewer", "difit", "--no-open"],
        )
        for cli_args in invalid_invocations:
            with self.subTest(cli_args=cli_args):
                proc = self.run_script("open_review.py", *cli_args)
                self.assertEqual(proc.returncode, 2)

        # 输出路径不得落在 Before 或 After 快照目录内部。
        inside_before = before / "nested" / "out.md"
        inside_after = after / "out.patch"
        for cli_args in (
            [str(before), str(after), "--markdown-file", str(inside_before)],
            [str(before), str(after), "--patch-file", str(inside_after)],
            [str(before), str(after), "--viewer", "pierre-diffs", "--no-open", "--output", str(before / "report.html")],
        ):
            with self.subTest(inside=cli_args):
                proc = self.run_script("open_review.py", *cli_args)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("outside both Before and After snapshots", proc.stderr)
        self.assertFalse(inside_before.exists())
        self.assertFalse(inside_after.exists())

        # 自动选择查看器应按新特性准确收敛候选集。
        observed: list[tuple[str, ...]] = []

        def fake_select(candidates: tuple[str, ...]) -> tuple[str, str]:
            """记录本次候选列表并提前中止后续启动。"""
            observed.append(candidates)
            raise ValueError("stop")

        with patch("open_review.select_viewer", side_effect=fake_select):
            for kwargs in (
                {"open_browser": False},
                {"output_path": self.workspace / "out.html"},
                {"wait": True},
                {"wait": True, "title": "Review"},
            ):
                with self.assertRaises(ValueError):
                    open_review.open_comparison(None, None, before, after, **kwargs)

        self.assertEqual(
            observed,
            [
                ("pierre-diffs",),
                ("pierre-diffs",),
                ("difit", "beyond-compare", "vscode"),
                ("beyond-compare", "vscode"),
            ],
        )

        # Python API 直接调用时也应拦截 wait 与 Pierre 专属参数的冲突。
        with self.assertRaisesRegex(ValueError, "--wait is not supported"):
            open_review.open_comparison(None, None, before, after, wait=True, open_browser=False)

    def test_wait_mode_and_startup_checks_for_difit_beyond_compare_and_vscode(self) -> None:
        """
        使用隔离 Python 子进程桩验证 difit、Beyond Compare、VS Code 的 --wait 行为、就绪输出刷新与启动报错。
        """
        before = self.workspace / "left.txt"
        after = self.workspace / "right.txt"
        before.write_bytes(b"line1\n")
        after.write_bytes(b"line2\n")
        patch_bytes = review_patch.create_patch(before, after)

        # 1) 验证 difit：启动即崩溃抛错；等待模式先触发 on_launched 再阻塞至放行退出。
        crash_entry = self.workspace / "fake_difit_crash.py"
        crash_entry.write_text("import sys\nsys.stderr.write('bind failed\\n')\nsys.exit(3)\n", encoding="utf-8")
        with patch.object(open_difit, "ENTRY", crash_entry):
            # 退出后循环会立即跳出，放宽上限避免 Windows/CI 冷启动子进程偏慢导致抖动。
            with patch.object(open_difit, "STARTUP_CHECK_SECONDS", 3.0):
                with self.assertRaisesRegex(ValueError, "bind failed"):
                    open_difit.open_comparison(sys.executable, patch_bytes)

        difit_release = self.workspace / "difit_release.flag"
        difit_seen = self.workspace / "difit_seen.txt"
        wait_entry = self.workspace / "fake_difit_wait.py"
        wait_entry.write_text(
            "import pathlib, sys, time\n"
            f"pathlib.Path({str(difit_seen)!r}).write_bytes(sys.stdin.buffer.read())\n"
            f"flag = pathlib.Path({str(difit_release)!r})\n"
            "deadline = time.monotonic() + 5\n"
            "while not flag.exists() and time.monotonic() < deadline:\n"
            "    time.sleep(0.05)\n",
            encoding="utf-8",
        )
        difit_callbacks: list[dict] = []

        def on_difit_launched(payload: dict) -> None:
            """确认回调发生在子进程退出前，随后放行子进程结束等待。"""
            difit_callbacks.append(dict(payload))
            difit_release.write_text("go", encoding="utf-8")

        with patch.object(open_difit, "ENTRY", wait_entry):
            with patch.object(open_difit, "STARTUP_CHECK_SECONDS", 0.15):
                difit_result = open_difit.open_comparison(
                    sys.executable,
                    patch_bytes,
                    wait=True,
                    on_launched=on_difit_launched,
                )
        self.assertEqual(len(difit_callbacks), 1)
        self.assertTrue(difit_callbacks[0]["waiting"])
        self.assertEqual(difit_result["status"], "launched")
        self.assertIn(b"-line1", difit_seen.read_bytes())
        self.assertIn(b"+line2", difit_seen.read_bytes())

        # 2) 验证 Beyond Compare：--wait 自动附加 solo 参数、先刷新 JSON 再阻塞；非 wait 识别崩溃与 0 码转交。
        bc_args_file = self.workspace / "bc_args.json"
        bc_release = self.workspace / "bc_release.flag"
        bc_stub = self.workspace / "fake_bc.py"
        bc_stub.write_text(
            "import json, pathlib, sys, time\n"
            f"pathlib.Path({str(bc_args_file)!r}).write_text(json.dumps(sys.argv[1:]), encoding='utf-8')\n"
            f"flag = pathlib.Path({str(bc_release)!r})\n"
            "deadline = time.monotonic() + 5\n"
            "while not flag.exists() and time.monotonic() < deadline:\n"
            "    time.sleep(0.05)\n",
            encoding="utf-8",
        )
        bc_callbacks: list[dict] = []
        original_bc_open = open_beyond_compare.open_comparison
        real_popen = subprocess.Popen

        def fake_bc_popen(
            _executable: str,
            left_path: Path,
            right_path: Path,
            title: str = "",
            *,
            solo: bool = False,
        ) -> subprocess.Popen:
            """把假 Beyond Compare 命令路由到 Python 桩脚本，保留真实参数构造。"""
            def intercept_popen(cmd: list[str], **kwargs: object) -> subprocess.Popen:
                return real_popen([sys.executable, str(bc_stub), *cmd[1:]], **kwargs)

            with patch.object(open_beyond_compare.subprocess, "Popen", side_effect=intercept_popen):
                return original_bc_open("BCompare.exe", left_path, right_path, title, solo=solo)

        def on_bc_launched(payload: dict) -> None:
            """在等待阶段放行假 Beyond Compare 进程退出。"""
            bc_callbacks.append(dict(payload))
            bc_release.write_text("go", encoding="utf-8")

        with patch.object(open_beyond_compare, "open_comparison", side_effect=fake_bc_popen):
            with patch.object(open_beyond_compare, "WAIT_STARTUP_CHECK_SECONDS", 0.1):
                bc_result = open_beyond_compare.launch_comparison(
                    "BCompare.exe",
                    before,
                    after,
                    "Title",
                    wait=True,
                    on_launched=on_bc_launched,
                )
        self.assertEqual(len(bc_callbacks), 1)
        self.assertTrue(bc_result["waiting"])
        recorded_bc_args = json.loads(bc_args_file.read_text(encoding="utf-8"))
        expected_solo = "/solo" if os.name == "nt" else "-solo"
        self.assertIn(expected_solo, recorded_bc_args)

        # 非 wait 模式下：0 码快速转交正常返回 launched；非 0 码立刻抛 ValueError。
        bc_handoff = self.workspace / "fake_bc_handoff.py"
        bc_handoff.write_text("import sys, time\ntime.sleep(0.05)\nsys.exit(0)\n", encoding="utf-8")
        bc_fail = self.workspace / "fake_bc_fail.py"
        bc_fail.write_text("import sys\nsys.exit(9)\n", encoding="utf-8")
        with patch.object(open_beyond_compare, "HANDOFF_CHECK_SECONDS", 3.0):
            with patch.object(
                open_beyond_compare,
                "open_comparison",
                side_effect=lambda *_a, **_kw: subprocess.Popen([sys.executable, str(bc_handoff)]),
            ):
                handoff_result = open_beyond_compare.launch_comparison("BCompare.exe", before, after)
            self.assertEqual(handoff_result["status"], "launched")
            with patch.object(
                open_beyond_compare,
                "open_comparison",
                side_effect=lambda *_a, **_kw: subprocess.Popen([sys.executable, str(bc_fail)]),
            ):
                with self.assertRaisesRegex(ValueError, "exited immediately"):
                    open_beyond_compare.launch_comparison("BCompare.exe", before, after)

        # 3) 验证 VS Code --wait：不派生 helper、先回调就绪结果、删除 marker 后自动回收 launch_dir。
        vscode_stub = self.workspace / "fake_vscode.py"
        vscode_stub.write_text(
            "import pathlib, sys, time\n"
            "args = sys.argv[1:]\n"
            "marker_path = pathlib.Path(args[args.index('--waitMarkerFilePath') + 1])\n"
            "time.sleep(0.25)\n"
            "marker_path.unlink(missing_ok=True)\n",
            encoding="utf-8",
        )
        vscode_callbacks: list[dict] = []
        real_popen = subprocess.Popen

        def fake_vscode_popen(cmd: list[str], **kwargs: object) -> subprocess.Popen:
            """用 Python 桩替换 VS Code 本体，验证 --waitMarkerFilePath 前台等待与回收。"""
            return real_popen([sys.executable, str(vscode_stub), *cmd[1:]], **kwargs)

        with patch.object(open_vscode, "launch_review", side_effect=AssertionError("must not spawn helper")):
            with patch.object(open_vscode.subprocess, "Popen", side_effect=fake_vscode_popen):
                vscode_result = open_vscode.open_comparison(
                    "Code.exe",
                    before,
                    after,
                    "VS Code Wait",
                    wait=True,
                    on_launched=lambda payload: vscode_callbacks.append(dict(payload)),
                )
        self.assertEqual(len(vscode_callbacks), 1)
        self.assertTrue(vscode_callbacks[0]["waiting"])
        self.assertEqual(vscode_result["status"], "launched")
        launch_dir = Path(vscode_result["status_file"]).parent.parent
        self.assertFalse(launch_dir.exists())

    def test_markdown_file_export_all_change_types_special_paths_and_formatting(self) -> None:
        """
        验证 --markdown-file 的 CLI 导出、全部文件变更类型、特殊路径、动态围栏与 Markdown 规范合规性。
        """
        before = self.workspace / "md_before"
        after = self.workspace / "md_after"
        before.mkdir()
        after.mkdir()

        # 修改文件含三反引号与四反引号以及 ++ / -- 前缀行，验证动态围栏与准确行数统计。
        (before / "docs guide.md").write_bytes(
            b"# Title\n```python\n--old\n```\n````text\nkeep\n````\n"
        )
        (after / "docs guide.md").write_bytes(
            b"# Title\n```python\n++new1\n++new2\n```\n````text\nkeep\n````\n"
        )
        # 新增文本文件与新增空文件（避免同批删除空文件被 git --find-renames 合并为改名）。
        (after / "added.txt").write_bytes(b"hello\nworld\n")
        (after / "empty_new.txt").write_bytes(b"")
        # 删除文本文件。
        (before / "removed.txt").write_bytes(b"bye\n")
        # 纯改名与改名兼改内容。
        (before / "pure_old.txt").write_bytes(b"same-line-1\nsame-line-2\nsame-line-3\n")
        (after / "pure_new.txt").write_bytes(b"same-line-1\nsame-line-2\nsame-line-3\n")
        (before / "rename_old.txt").write_bytes(b"alpha\nbeta\ngamma\ndelta\n")
        (after / "rename_new.txt").write_bytes(b"alpha\nbeta-edited\ngamma\ndelta\n")
        # 二进制文件修改与含中文及反引号的路径。
        (before / "blob.bin").write_bytes(b"\x00\x01\x02\x03")
        (after / "blob.bin").write_bytes(b"\x00\x01\x04\x05")
        (after / "中文 `note`.txt").write_bytes(b"ok\n")

        md_output = self.workspace / "review.md"
        proc = self.run_script(
            "open_review.py",
            str(before),
            str(after),
            "--markdown-file",
            str(md_output),
            "--title",
            "Release Prep Review",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["status"], "generated")
        self.assertEqual(Path(payload["markdown"]).resolve(), md_output.resolve())
        self.assertEqual(payload["files"], 8)
        # 手算：docs guide.md (+2/-1) + added.txt (+2/-0) + removed.txt (+0/-1)
        # + rename_new.txt (+1/-1) + 中文 `note`.txt (+1/-0) = +6 / -3。
        self.assertEqual(payload["additions"], 6)
        self.assertEqual(payload["deletions"], 3)

        md_text = md_output.read_text(encoding="utf-8")
        self.assertTrue(md_text.startswith("# Release Prep Review\n\n"))
        self.assertTrue(md_text.endswith("\n"))
        self.assertFalse(md_text.endswith("\n\n"))
        self.assertIn("- **Changed files**: 8 (`+6` / `-3`)", md_text)
        self.assertIn("## Summary", md_text)
        # 清爽统一差异省略 diff --git 与 index 头部，普通路径无冗余双引号。
        self.assertNotIn("diff --git ", md_text)
        self.assertNotIn("\nindex ", md_text)
        self.assertIn("--- /dev/null\n+++ b/added.txt\n", md_text)
        # 含四反引号正文的文件使用五反引号围栏包裹。
        self.assertIn("`````diff\n", md_text)
        self.assertIn("Empty file added.", md_text)
        self.assertIn("Renamed without content changes.", md_text)
        self.assertIn("Binary file changed.", md_text)
        self.assertIn("``中文 `note`.txt``", md_text)

        # 单独验证删除空文件的输出（防止与新增空文件共存时被识别为改名）。
        empty_del_before = self.workspace / "empty_del_before"
        empty_del_after = self.workspace / "empty_del_after"
        empty_del_before.mkdir()
        empty_del_after.mkdir()
        (empty_del_before / "empty_old.txt").write_bytes(b"")
        empty_del_md = self.workspace / "empty_del.md"
        del_proc = self.run_script(
            "open_review.py",
            str(empty_del_before),
            str(empty_del_after),
            "--markdown-file",
            str(empty_del_md),
        )
        self.assertEqual(del_proc.returncode, 0, del_proc.stderr)
        self.assertIn("Empty file deleted.", empty_del_md.read_text(encoding="utf-8"))

        # 目标文件已存在时拒绝覆盖；快照无变化时不创建文件。
        overwrite = self.run_script("open_review.py", str(before), str(after), "--markdown-file", str(md_output))
        self.assertEqual(overwrite.returncode, 2)
        same_dir = self.workspace / "md_same"
        shutil.copytree(before, same_dir)
        no_change_md = self.workspace / "none.md"
        same_proc = self.run_script("open_review.py", str(before), str(same_dir), "--markdown-file", str(no_change_md))
        self.assertEqual(same_proc.returncode, 0, same_proc.stderr)
        self.assertEqual(json.loads(same_proc.stdout)["status"], "no-changes")
        self.assertFalse(no_change_md.exists())

        # 直接校验带竖线、双引号、控制字符路径及文件权限变更的补丁渲染。
        synthetic_patch = (
            b'diff --git "a/dir/a|b\\"c.sh" "b/dir/a|b\\"c.sh"\n'
            b"old mode 100644\n"
            b"new mode 100755\n"
            b'diff --git "a/ctrl\\a/\\001f.txt" "b/ctrl\\a/\\001f.txt"\n'
            b"index 1111111..2222222 100644\n"
            b'--- "a/ctrl\\a/\\001f.txt"\n'
            b'+++ "b/ctrl\\a/\\001f.txt"\n'
            b"@@ -1 +1 @@\n"
            b"-old\n"
            b"+new\n"
            b'diff --git "a/exec.sh" "b/exec.sh"\n'
            b"old mode 100644\n"
            b"new mode 100755\n"
            b"index 1111111..2222222\n"
            b'--- "a/exec.sh"\n'
            b'+++ "b/exec.sh"\n'
            b"@@ -1 +1 @@\n"
            b"-echo old\n"
            b"+echo new\n"
        )
        rendered, stats = review_markdown.render_markdown_review(synthetic_patch)
        self.assertEqual(stats, {"files": 3, "additions": 2, "deletions": 2})
        self.assertIn('| `dir/a\\|b"c.sh` | Mode changed | `100644` -> `100755` |', rendered)
        self.assertIn("File mode changed: `100644` -> `100755`.", rendered)
        self.assertIn("--- a/exec.sh\n+++ b/exec.sh\n", rendered)
        self.assertNotIn("\x07", rendered)
        self.assertNotIn("\x01", rendered)
        self.assertIn('--- "a/ctrl\\a/\\001f.txt"\n+++ "b/ctrl\\a/\\001f.txt"\n', rendered)
        self.assertIn("| `ctrl\\a/\\001f.txt` | Modified | `+1` / `-1` |", rendered)

    def test_eol_detection_and_lossless_patch_normalization(self) -> None:
        """
        验证行尾分类、跨场景行尾变更检测以及无损行尾规范化补丁（含末尾换行符、改名与全文上下文）。
        """
        # 1) 验证 detect_eol 的 5 种基础分类。
        self.assertEqual(review_patch.detect_eol(b""), "none")
        self.assertEqual(review_patch.detect_eol(b"single line"), "none")
        self.assertEqual(review_patch.detect_eol(b"a\nb\n"), "LF")
        self.assertEqual(review_patch.detect_eol(b"a\r\nb\r\n"), "CRLF")
        self.assertEqual(review_patch.detect_eol(b"a\rb\r"), "CR")
        self.assertEqual(review_patch.detect_eol(b"a\r\nb\n"), "Mixed")

        # 2) 构造覆盖仅行尾变更、正文+行尾、末尾换行符删除、改名、二进制与同 CRLF 修改的目录快照。
        before = self.workspace / "eol_before"
        after = self.workspace / "eol_after"
        before.mkdir()
        after.mkdir()
        (before / "content_and_eol.py").write_bytes(b"a = 1\nb = 2\nc = 3\n")
        (after / "content_and_eol.py").write_bytes(b"a = 1\r\nb = 20\r\nc = 3\r\n")
        (before / "pure_eol.txt").write_bytes(b"line1\nline2\n")
        (after / "pure_eol.txt").write_bytes(b"line1\r\nline2\r\n")
        (before / "eof_lf_only.txt").write_bytes(b"x\ny\n")
        (after / "eof_lf_only.txt").write_bytes(b"x\ny")
        (before / "eof_and_eol.txt").write_bytes(b"p\nq\n")
        (after / "eof_and_eol.txt").write_bytes(b"p\r\nq")
        (before / "mixed_to_lf.txt").write_bytes(b"m1\r\nm2\nm3\n")
        (after / "mixed_to_lf.txt").write_bytes(b"m1\nm2\nm3\n")
        (before / "same_crlf.txt").write_bytes(b"k1\r\nk2\r\n")
        (after / "same_crlf.txt").write_bytes(b"k1\r\nk2-edit\r\n")
        rename_body = "".join(f"row_{i}\n" for i in range(15))
        (before / "old_name.txt").write_bytes(rename_body.encode("utf-8"))
        (after / "new_name.txt").write_bytes(rename_body.replace("\n", "\r\n").encode("utf-8"))
        (before / "bin.dat").write_bytes(b"\x00\x01\r\n\x02")
        (after / "bin.dat").write_bytes(b"\x00\x01\n\x02")

        raw_patch = review_patch.create_patch(before, after)
        analysis = review_patch.analyze_patch(before, after, raw_patch)
        by_path = {change.path: change for change in analysis.eol_changes}

        # 仅真正发生行尾变化的文件被检出；纯 LF 末尾换行符修改、同 CRLF 修改与二进制文件不被误报。
        self.assertEqual(
            set(by_path.keys()),
            {"content_and_eol.py", "pure_eol.txt", "eof_and_eol.txt", "mixed_to_lf.txt", "new_name.txt"},
        )
        self.assertEqual((by_path["content_and_eol.py"].before, by_path["content_and_eol.py"].after, by_path["content_and_eol.py"].eol_only), ("LF", "CRLF", False))
        self.assertEqual((by_path["pure_eol.txt"].before, by_path["pure_eol.txt"].after, by_path["pure_eol.txt"].eol_only), ("LF", "CRLF", True))
        self.assertEqual((by_path["eof_and_eol.txt"].before, by_path["eof_and_eol.txt"].after, by_path["eof_and_eol.txt"].eol_only), ("LF", "CRLF", False))
        self.assertEqual((by_path["mixed_to_lf.txt"].before, by_path["mixed_to_lf.txt"].after, by_path["mixed_to_lf.txt"].eol_only), ("Mixed", "LF", True))
        self.assertEqual(by_path["new_name.txt"].prev_path, "old_name.txt")
        self.assertTrue(by_path["new_name.txt"].eol_only)

        # 规范化补丁应保留全部 8 个文件、消除行尾噪音并保留末尾换行符差异。
        norm_patch = review_patch.normalize_patch_eol(before, after, raw_patch, analysis.eol_changes)
        norm_summary = review_patch.summarize_patch(norm_patch)
        self.assertEqual(norm_summary["files"], 8)
        # 实际内容改动：content_and_eol (+1/-1)、eof_lf_only (+1/-1)、eof_and_eol (+1/-1)、same_crlf (+1/-1)。
        self.assertEqual(norm_summary["additions"], 4)
        self.assertEqual(norm_summary["deletions"], 4)
        self.assertIn(b"\\ No newline at end of file", norm_patch)
        self.assertIn(b'diff --git "a/pure_eol.txt" "b/pure_eol.txt"', norm_patch)
        self.assertIn(b"rename from old_name.txt", norm_patch)
        self.assertIn(b"rename to new_name.txt", norm_patch)

        # 全文上下文规范化与紧凑规范化的文件头应逐块严格对齐。
        raw_full = review_patch.create_patch(before, after, full_context=True)
        norm_full = review_patch.normalize_patch_eol(before, after, raw_full, analysis.eol_changes, full_context=True)
        compact_blocks = review_patch.split_patch_blocks(norm_patch)
        full_blocks = review_patch.split_patch_blocks(norm_full)
        self.assertEqual(len(compact_blocks), len(full_blocks))
        for compact_block, full_block in zip(compact_blocks, full_blocks):
            self.assertEqual(compact_block.split(b"\n@@ ", 1)[0], full_block.split(b"\n@@ ", 1)[0])

        # 3) 验证不同文件名的单文件对比也能准确检测并规范化行尾变化。
        single_before = self.workspace / "old_single.txt"
        single_after = self.workspace / "new_single.txt"
        single_before.write_bytes(b"s1\ns2\ns3\n")
        single_after.write_bytes(b"s1\r\ns2-changed\r\ns3\r\n")
        single_raw = review_patch.create_patch(single_before, single_after)
        single_analysis = review_patch.analyze_patch(single_before, single_after, single_raw)
        self.assertEqual(len(single_analysis.eol_changes), 1)
        self.assertEqual(single_analysis.eol_changes[0].prev_path, "old_single.txt")
        self.assertEqual(single_analysis.eol_changes[0].path, "new_single.txt")
        single_norm = review_patch.normalize_patch_eol(single_before, single_after, single_raw, single_analysis.eol_changes)
        self.assertEqual(review_patch.summarize_patch(single_norm), {"files": 1, "additions": 1, "deletions": 1})

    def test_exact_eol_cli_validation_auto_selection_and_patch_json_stats(self) -> None:
        """
        验证 --exact-eol 的参数互斥校验、自动查看器筛选以及 --patch-file 的逐字节保留与 JSON 告警输出。
        """
        before = self.workspace / "cli_eol_before"
        after = self.workspace / "cli_eol_after"
        before.mkdir()
        after.mkdir()
        (before / "note.txt").write_bytes(b"alpha\nbeta\ngamma\n")
        (after / "note.txt").write_bytes(b"alpha\r\nbeta-new\r\ngamma\r\n")

        # 不支持 --exact-eol 的模式和查看器必须以退出码 2 拒绝。
        invalid_invocations = (
            [str(before), str(after), "--patch-file", str(self.workspace / "bad.patch"), "--exact-eol"],
            [str(before), str(after), "--viewer", "beyond-compare", "--exact-eol"],
            [str(before), str(after), "--viewer", "vscode", "--exact-eol"],
            [str(before), str(after), "--wait", "--title", "Conflict", "--exact-eol"],
        )
        for cli_args in invalid_invocations:
            with self.subTest(cli_args=cli_args):
                proc = self.run_script("open_review.py", *cli_args)
                self.assertEqual(proc.returncode, 2)

        # 省略 --viewer 并传 --exact-eol 时，自动筛选应仅保留网页查看器。
        observed: list[tuple[str, ...]] = []

        def fake_select(candidates: tuple[str, ...]) -> tuple[str, str]:
            """记录本次候选集并提前结束。"""
            observed.append(candidates)
            raise ValueError("stop")

        with patch("open_review.select_viewer", side_effect=fake_select):
            for kwargs in (
                {"exact_eol": True},
                {"exact_eol": True, "wait": True},
                {"exact_eol": True, "title": "Exact"},
            ):
                with self.assertRaises(ValueError):
                    open_review.open_comparison(None, None, before, after, **kwargs)
        self.assertEqual(observed, [("pierre-diffs", "difit"), ("difit",), ("pierre-diffs",)])

        # --patch-file 仍输出逐字节精确补丁，同时在 JSON 中报告行数统计与 eol_changes 告警。
        patch_out = self.workspace / "exact.patch"
        proc = self.run_script("open_review.py", str(before), str(after), "--patch-file", str(patch_out))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["files"], 1)
        self.assertEqual(payload["additions"], 3)
        self.assertEqual(payload["deletions"], 3)
        self.assertEqual(
            payload["eol_changes"],
            [{"path": "note.txt", "before": "LF", "after": "CRLF", "eol_only": False}],
        )
        self.assertIn(b"+alpha\r\n", patch_out.read_bytes())

    def test_markdown_file_eol_normalization_and_exact_eol_mode(self) -> None:
        """
        验证 --markdown-file 默认折叠行尾噪音并标注行尾变更，以及 --exact-eol 保留原始行尾统计。
        """
        before = self.workspace / "md_eol_before"
        after = self.workspace / "md_eol_after"
        before.mkdir()
        after.mkdir()
        (before / "edited.py").write_bytes(b"x = 1\ny = 2\nz = 3\n")
        (after / "edited.py").write_bytes(b"x = 1\r\ny = 20\r\nz = 3\r\n")
        (before / "pure.md").write_bytes(b"hello\nworld\n")
        (after / "pure.md").write_bytes(b"hello\r\nworld\r\n")

        # 默认模式：折叠行尾噪音，仅展示 y = 2 -> y = 20，仅行尾变更的文件输出明确文字说明。
        clean_md = self.workspace / "clean.md"
        clean_proc = self.run_script(
            "open_review.py",
            str(before),
            str(after),
            "--markdown-file",
            str(clean_md),
            "--title",
            "EOL Check",
        )
        self.assertEqual(clean_proc.returncode, 0, clean_proc.stderr)
        clean_payload = json.loads(clean_proc.stdout)
        self.assertEqual(clean_payload["files"], 2)
        self.assertEqual(clean_payload["additions"], 1)
        self.assertEqual(clean_payload["deletions"], 1)
        self.assertEqual(len(clean_payload["eol_changes"]), 2)

        clean_text = clean_md.read_text(encoding="utf-8")
        self.assertIn("- **Changed files**: 2 (`+1` / `-1`; line endings changed in 2 files)", clean_text)
        self.assertIn("| `edited.py` | Modified | `+1` / `-1`, `LF` -> `CRLF` |", clean_text)
        self.assertIn("| `pure.md` | Modified | `LF` -> `CRLF` |", clean_text)
        self.assertIn("Line endings changed: `LF` -> `CRLF` (no text content changes).", clean_text)
        self.assertNotIn("-x = 1\n", clean_text)
        self.assertIn("-y = 2\n+y = 20\n", clean_text)

        # --exact-eol 模式：保留逐字节原始行尾统计，同时仍输出行尾变更说明与 JSON 告警。
        exact_md = self.workspace / "exact.md"
        exact_proc = self.run_script(
            "open_review.py",
            str(before),
            str(after),
            "--markdown-file",
            str(exact_md),
            "--exact-eol",
        )
        self.assertEqual(exact_proc.returncode, 0, exact_proc.stderr)
        exact_payload = json.loads(exact_proc.stdout)
        self.assertEqual(exact_payload["additions"], 5)
        self.assertEqual(exact_payload["deletions"], 5)
        self.assertEqual(len(exact_payload["eol_changes"]), 2)
        self.assertIn("Line endings changed: `LF` -> `CRLF`.", exact_md.read_text(encoding="utf-8"))

    def test_overwrite_cli_validation_replacement_guards_and_atomic_rollback(self) -> None:
        """
        验证 --overwrite 的参数校验矩阵、默认报错指引、覆盖替换、安全防护、no-changes 保护及原子替换失败回滚。
        """
        before = self.workspace / "ow_before"
        after = self.workspace / "ow_after"
        before.mkdir()
        after.mkdir()
        (before / "item.txt").write_bytes(b"v1\n")
        (after / "item.txt").write_bytes(b"v2\n")

        # 1) 缺少 --output / --patch-file / --markdown-file 时，--overwrite 必须以退出码 2 被拒绝。
        invalid_invocations = (
            [str(before), str(after), "--overwrite"],
            [str(before), str(after), "--viewer", "pierre-diffs", "--overwrite"],
            [str(before), str(after), "--viewer", "difit", "--overwrite"],
            [str(before), str(after), "--viewer", "beyond-compare", "--overwrite"],
            [str(before), str(after), "--viewer", "vscode", "--overwrite"],
            [str(before), str(after), "--no-open", "--overwrite"],
            [str(before), str(after), "--viewer", "beyond-compare", "--output", str(self.workspace / "bad.html"), "--overwrite"],
        )
        for cli_args in invalid_invocations:
            with self.subTest(cli_args=cli_args):
                proc = self.run_script("open_review.py", *cli_args)
                self.assertEqual(proc.returncode, 2)

        with self.assertRaisesRegex(ValueError, "--overwrite requires --output"):
            open_review.open_comparison(None, None, before, after, overwrite=True)

        # 2) 默认不传 --overwrite 时，已存在目标返回附带 --overwrite 指引的错误；传入 --overwrite 时替换成功。
        patch_target = self.workspace / "out.patch"
        patch_target.write_bytes(b"stale-patch\n")
        patch_blocked = self.run_script("open_review.py", str(before), str(after), "--patch-file", str(patch_target))
        self.assertEqual(patch_blocked.returncode, 2)
        self.assertIn("--overwrite", patch_blocked.stderr)
        self.assertEqual(patch_target.read_bytes(), b"stale-patch\n")

        patch_replaced = self.run_script(
            "open_review.py",
            str(before),
            str(after),
            "--patch-file",
            str(patch_target),
            "--overwrite",
        )
        self.assertEqual(patch_replaced.returncode, 0, patch_replaced.stderr)
        self.assertEqual(json.loads(patch_replaced.stdout)["status"], "generated")
        self.assertIn(b"-v1\n+v2\n", patch_target.read_bytes())

        md_target = self.workspace / "out.md"
        md_target.write_text("stale-markdown\n", encoding="utf-8")
        md_blocked = self.run_script("open_review.py", str(before), str(after), "--markdown-file", str(md_target))
        self.assertEqual(md_blocked.returncode, 2)
        self.assertIn("--overwrite", md_blocked.stderr)
        self.assertEqual(md_target.read_text(encoding="utf-8"), "stale-markdown\n")

        md_replaced = self.run_script(
            "open_review.py",
            str(before),
            str(after),
            "--markdown-file",
            str(md_target),
            "--title",
            "Refreshed",
            "--overwrite",
        )
        self.assertEqual(md_replaced.returncode, 0, md_replaced.stderr)
        self.assertEqual(json.loads(md_replaced.stdout)["status"], "generated")
        md_body = md_target.read_text(encoding="utf-8")
        self.assertTrue(md_body.startswith("# Refreshed\n\n"))
        self.assertIn("-v1\n+v2\n", md_body)

        # 3) --overwrite 仍拒绝覆盖 Before / After 快照内路径与已有目录。
        for inside_args in (
            [str(before), str(after), "--patch-file", str(before / "item.txt"), "--overwrite"],
            [str(before), str(after), "--markdown-file", str(after / "item.txt"), "--overwrite"],
            [str(before), str(after), "--viewer", "pierre-diffs", "--no-open", "--output", str(before / "item.txt"), "--overwrite"],
        ):
            with self.subTest(inside_args=inside_args):
                proc = self.run_script("open_review.py", *inside_args)
                self.assertEqual(proc.returncode, 2)
                self.assertIn("outside both Before and After snapshots", proc.stderr)
        self.assertEqual((before / "item.txt").read_bytes(), b"v1\n")
        self.assertEqual((after / "item.txt").read_bytes(), b"v2\n")

        existing_dir = self.workspace / "existing_dir"
        existing_dir.mkdir()
        dir_proc = self.run_script(
            "open_review.py",
            str(before),
            str(after),
            "--patch-file",
            str(existing_dir),
            "--overwrite",
        )
        self.assertEqual(dir_proc.returncode, 2)
        self.assertIn("directory", dir_proc.stderr.lower())
        with self.assertRaises(IsADirectoryError):
            review_output.write_output_file(existing_dir, b"data", overwrite=True)

        # 4) 拒绝覆盖符号链接（通过确定性桩确保所有平台均可验证，并在系统允许时补充真实符号链接校验）。
        fake_symlink = self.workspace / "fake-link.patch"
        fake_symlink.write_bytes(b"original-link-content\n")
        with patch.object(Path, "is_symlink", return_value=True):
            with self.assertRaisesRegex(ValueError, "Refusing to overwrite symbolic link"):
                review_output.write_output_file(fake_symlink, b"new-content\n", overwrite=True)
        self.assertEqual(fake_symlink.read_bytes(), b"original-link-content\n")

        real_target = self.workspace / "real-target.txt"
        real_target.write_bytes(b"keep-real-target\n")
        real_link = self.workspace / "real-link.patch"
        try:
            os.symlink(real_target, real_link)
        except (OSError, NotImplementedError):
            pass
        else:
            symlink_proc = self.run_script(
                "open_review.py",
                str(before),
                str(after),
                "--patch-file",
                str(real_link),
                "--overwrite",
            )
            self.assertEqual(symlink_proc.returncode, 2)
            self.assertIn("symbolic link", symlink_proc.stderr)
            self.assertEqual(real_target.read_bytes(), b"keep-real-target\n")

        # 5) 快照一致（no-changes）时，即使传入 --overwrite 也必须完整保留目标既有文件。
        same_dir = self.workspace / "ow_same"
        shutil.copytree(before, same_dir)
        keep_patch = self.workspace / "keep.patch"
        keep_patch.write_bytes(b"do-not-touch-patch\n")
        keep_md = self.workspace / "keep.md"
        keep_md.write_text("do-not-touch-md\n", encoding="utf-8")

        no_change_patch = self.run_script(
            "open_review.py",
            str(before),
            str(same_dir),
            "--patch-file",
            str(keep_patch),
            "--overwrite",
        )
        self.assertEqual(no_change_patch.returncode, 0, no_change_patch.stderr)
        self.assertEqual(json.loads(no_change_patch.stdout)["status"], "no-changes")
        self.assertEqual(keep_patch.read_bytes(), b"do-not-touch-patch\n")

        no_change_md = self.run_script(
            "open_review.py",
            str(before),
            str(same_dir),
            "--markdown-file",
            str(keep_md),
            "--overwrite",
        )
        self.assertEqual(no_change_md.returncode, 0, no_change_md.stderr)
        self.assertEqual(json.loads(no_change_md.stdout)["status"], "no-changes")
        self.assertEqual(keep_md.read_text(encoding="utf-8"), "do-not-touch-md\n")

        # 6) 原子替换失败时清理同目录临时文件并保持既有目标完好无损。
        atomic_dir = self.workspace / "atomic_check"
        atomic_dir.mkdir()
        atomic_target = atomic_dir / "report.patch"
        atomic_target.write_bytes(b"original-bytes\n")
        with patch("review_output.os.replace", side_effect=OSError("simulated replace failure")):
            with self.assertRaisesRegex(OSError, "simulated replace failure"):
                review_output.write_output_file(atomic_target, b"replacement-bytes\n", overwrite=True)
        self.assertEqual(atomic_target.read_bytes(), b"original-bytes\n")
        self.assertEqual([entry.name for entry in atomic_dir.iterdir()], ["report.patch"])

        # 7) 默认非覆盖模式遇到已有目录或符号链接时不误导提示 --overwrite，覆盖模式拒绝非普通文件并保留 POSIX 权限。
        with self.assertRaises(IsADirectoryError) as dir_default_ctx:
            review_output.write_output_file(existing_dir, b"data", overwrite=False)
        self.assertNotIn("--overwrite", str(dir_default_ctx.exception))

        with patch.object(Path, "is_symlink", return_value=True):
            with self.assertRaises(FileExistsError) as link_default_ctx:
                review_output.write_output_file(fake_symlink, b"data", overwrite=False)
        self.assertIn("symbolic link", str(link_default_ctx.exception))
        self.assertNotIn("--overwrite", str(link_default_ctx.exception))

        fake_fifo = self.workspace / "fake-fifo.patch"
        fake_fifo_stat = os.stat_result((stat.S_IFIFO | 0o644, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        with patch.object(Path, "is_symlink", return_value=False), patch.object(Path, "is_dir", return_value=False), patch.object(Path, "lstat", return_value=fake_fifo_stat):
            with self.assertRaisesRegex(ValueError, "non-regular file"):
                review_output.write_output_file(fake_fifo, b"data", overwrite=True)

        if hasattr(os, "mkfifo"):
            real_fifo = self.workspace / "real-fifo.patch"
            os.mkfifo(real_fifo)
            with self.assertRaisesRegex(ValueError, "non-regular file"):
                review_output.write_output_file(real_fifo, b"data", overwrite=True)

        posix_existing = self.workspace / "posix-existing.patch"
        posix_existing.write_bytes(b"old\n")
        existing_stat = os.stat_result((stat.S_IFREG | 0o640, 0, 0, 1, 0, 0, 4, 0, 0, 0))
        chmod_calls: list[int] = []
        with patch.object(review_output.os, "name", "posix"), patch.object(Path, "lstat", return_value=existing_stat), patch.object(review_output.os, "chmod", side_effect=lambda _p, mode: chmod_calls.append(mode)):
            review_output.write_output_file(posix_existing, b"new\n", overwrite=True)
        self.assertEqual(chmod_calls, [0o640])

        posix_fresh = self.workspace / "posix-fresh.patch"
        chmod_calls.clear()
        with patch.object(review_output.os, "name", "posix"), patch.object(review_output.os, "umask", side_effect=[0o027, 0o027]), patch.object(review_output.os, "chmod", side_effect=lambda _p, mode: chmod_calls.append(mode)):
            review_output.write_output_file(posix_fresh, b"fresh\n", overwrite=True)
        self.assertEqual(chmod_calls, [0o640])

        if os.name != "nt":
            real_posix_target = self.workspace / "real-posix-mode.patch"
            real_posix_target.write_bytes(b"old\n")
            os.chmod(real_posix_target, 0o640)
            review_output.write_output_file(real_posix_target, b"updated\n", overwrite=True)
            self.assertEqual(stat.S_IMODE(real_posix_target.lstat().st_mode), 0o640)


if __name__ == "__main__":
    unittest.main()
