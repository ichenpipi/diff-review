"""
Pierre Diffs 10 语言渲染、图标资产、VS Code 扩展语法与文档链接测试套件。

文档、图标与 HTML 语言选项校验仅依赖 Python 标准库；
涉及 Node.js 与 @pierre/diffs 渲染的测试在已安装依赖时执行（设置
DIFF_REVIEW_REQUIRE_PIERRE=1 时强制要求依赖就绪）。
"""

from __future__ import annotations

import base64
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import webbrowser
import xml.etree.ElementTree as ET


# 仓库根目录与脚本目录绝对路径。
REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import open_pierre_diffs  # noqa: E402
import open_review  # noqa: E402
import review_patch  # noqa: E402


def github_slug(heading: str) -> str:
    """
    按 GitHub Markdown 规则将标题文本转换为锚点标识。
    """
    slug = heading.strip().lower()
    slug = re.sub(r"`([^`]*)`", r"\1", slug)
    slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
    slug = re.sub(r"\s+", "-", slug)
    return slug


class DocsAndAssetsTestCase(unittest.TestCase):
    """
    校验多语言文档链接与锚点、图标资产格式以及 HTML 语言下拉列表一致性。
    """

    def test_all_10_readmes_links_and_anchors(self) -> None:
        """
        验证仓库内全部 Markdown 文件的相对路径链接与同/跨文件标题锚点均有效。
        """
        expected_docs = (
            "README.zh-CN.md",
            "README.zh-TW.md",
            "README.ja.md",
            "README.ko.md",
            "README.es.md",
            "README.fr.md",
            "README.de.md",
            "README.pt.md",
            "README.ru.md",
        )
        for name in expected_docs:
            self.assertTrue((REPO_ROOT / "docs" / name).is_file(), f"Missing docs/{name}")

        # 收集仓库内所有需要校验的 Markdown 文档及其标题锚点。
        md_files = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "SKILL.md",
            REPO_ROOT / "CHANGELOG.md",
            REPO_ROOT / "CONTRIBUTING.md",
            *sorted((REPO_ROOT / "docs").glob("*.md")),
            *sorted((REPO_ROOT / "references").glob("*.md")),
        ]
        headings_by_file: dict[Path, set[str]] = {}
        heading_re = re.compile(r"^#{1,6}\s+(.+)$", re.MULTILINE)
        for md_path in md_files:
            content = md_path.read_text(encoding="utf-8")
            headings_by_file[md_path.resolve()] = {github_slug(h) for h in heading_re.findall(content)}

        # 逐文件校验相对路径和锚点，忽略外部 URL 与邮件链接。
        link_re = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
        img_re = re.compile(r'<img\s+[^>]*src="([^"]+)"')
        broken: list[tuple[str, str, str]] = []
        for md_path in md_files:
            content = md_path.read_text(encoding="utf-8")
            targets = link_re.findall(content) + img_re.findall(content)
            for target in targets:
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                if target.startswith("#"):
                    if target[1:] not in headings_by_file[md_path.resolve()]:
                        broken.append((str(md_path.relative_to(REPO_ROOT)), target, "missing local anchor"))
                    continue
                if "#" in target:
                    path_part, anchor = target.split("#", 1)
                else:
                    path_part, anchor = target, None
                resolved = (md_path.parent / path_part).resolve()
                if not resolved.exists():
                    broken.append((str(md_path.relative_to(REPO_ROOT)), target, "missing file"))
                elif anchor is not None and resolved in headings_by_file and anchor not in headings_by_file[resolved]:
                    broken.append((str(md_path.relative_to(REPO_ROOT)), target, "missing target anchor"))

        self.assertEqual(broken, [], f"Broken links/anchors: {broken}")

    def test_icons_and_html_language_options(self) -> None:
        """
        验证 SVG 图标格式、256x256 PNG 尺寸以及 HTML 语言选项与 Python 列表一致。
        """
        # 校验三份核心 SVG 为合法 XML。
        for rel in (
            "assets/logo.svg",
            "assets/pierre-diffs/review-mark.svg",
            "assets/pierre-diffs/review-icons.svg",
        ):
            svg_path = REPO_ROOT / rel
            self.assertTrue(svg_path.is_file(), f"Missing {rel}")
            ET.fromstring(svg_path.read_text(encoding="utf-8"))

        # 校验 logo.png 为 256x256 的 PNG 图像。
        png_bytes = (REPO_ROOT / "assets" / "logo.png").read_bytes()
        self.assertEqual(png_bytes[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", png_bytes[16:24])
        self.assertEqual((width, height), (256, 256))

        # 校验 review-pierre.html 中的语言下拉项与 SUPPORTED_LANGUAGES 一致。
        html = (REPO_ROOT / "assets" / "pierre-diffs" / "review-pierre.html").read_text(encoding="utf-8")
        select_match = re.search(r'<select id="report-language"[^>]*>(.*?)</select>', html, re.DOTALL)
        self.assertIsNotNone(select_match)
        assert select_match is not None
        options = tuple(re.findall(r'<option value="([^"]+)">', select_match.group(1)))
        self.assertEqual(options, open_review.SUPPORTED_LANGUAGES)


class PierreDiffsAndExtensionTestCase(unittest.TestCase):
    """
    校验 VS Code 扩展语法、Pierre Diffs 10 语言包一致性以及离线 HTML 端到端生成。
    """

    def _require_pierre_node(self) -> str:
        """
        返回可用的 Node.js 22+ 路径；未安装 Pierre Diffs 依赖时按环境变量决定跳过或失败。
        """
        try:
            return open_pierre_diffs.resolve_executable()
        except (FileNotFoundError, ValueError) as error:
            if os.environ.get("DIFF_REVIEW_REQUIRE_PIERRE") == "1":
                self.fail(f"Pierre Diffs environment required but unavailable: {error}")
            self.skipTest(str(error))
            raise AssertionError("unreachable")

    def test_vscode_extension_syntax(self) -> None:
        """
        验证 assets/vscode-review/extension.js 通过 Node.js 语法检查。
        """
        node = self._require_pierre_node()
        extension_js = REPO_ROOT / "assets" / "vscode-review" / "extension.js"
        proc = subprocess.run([node, "--check", str(extension_js)], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_all_10_locales_parity_and_icu_compilation(self) -> None:
        """
        验证 10 种语言包键集合完全对齐，且全部 ICU 复数模板均可通过 @pierre/diffs 编译。
        """
        node = self._require_pierre_node()
        check_script = (
            "import('./assets/pierre-diffs/review-locales.mjs').then(async (m) => {"
            "  const { i18n } = await import('./assets/pierre-diffs/node_modules/@pierre/diffs/dist/index.js');"
            "  const uiKeys = Object.keys(m.UI_MESSAGES['zh-CN']).sort();"
            "  const diffKeys = Object.keys(m.DIFF_MESSAGES['zh-CN']).sort();"
            "  for (const lang of m.SUPPORTED_LANGUAGES) {"
            "    if (!m.LOADING_LABELS[lang] || !m.LOAD_ERRORS[lang]) throw new Error('Missing boot copy: ' + lang);"
            "    if (lang === 'en') continue;"
            "    if (JSON.stringify(Object.keys(m.UI_MESSAGES[lang]).sort()) !== JSON.stringify(uiKeys)) {"
            "      throw new Error('UI_MESSAGES mismatch: ' + lang);"
            "    }"
            "    if (JSON.stringify(Object.keys(m.DIFF_MESSAGES[lang]).sort()) !== JSON.stringify(diffKeys)) {"
            "      throw new Error('DIFF_MESSAGES mismatch: ' + lang);"
            "    }"
            "    i18n.set({ locale: lang, messages: m.DIFF_MESSAGES[lang] });"
            "    for (const c of [0, 1, 2, 5, 21]) {"
            "      if (!i18n.t('unmodifiedLines', { count: c })) throw new Error('Empty unmodifiedLines: ' + lang);"
            "      if (!i18n.t('searchResultCount', { count: c })) throw new Error('Empty searchResultCount: ' + lang);"
            "    }"
            "    if (!i18n.t('searchResultPosition', { index: 1, count: 3 })) {"
            "      throw new Error('Empty searchResultPosition: ' + lang);"
            "    }"
            "  }"
            "}).catch((err) => { console.error(err); process.exit(1); });"
        )
        proc = subprocess.run(
            [node, "--input-type=module", "-e", check_script],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_pierre_diffs_renders_all_10_languages_and_handles_browser_error(self) -> None:
        """
        验证 Pierre Diffs 在 10 种语言下均可生成完整离线 HTML，且浏览器启动异常时降级返回 generated。
        """
        node = self._require_pierre_node()
        with tempfile.TemporaryDirectory(prefix="diff-review-pierre-test-") as tmp:
            root = Path(tmp)
            before = root / "before"
            after = root / "after"
            before.mkdir()
            after.mkdir()
            (before / "app.js").write_bytes(b"console.log('old');\n\nconsole.log('tail');\n")
            (after / "app.js").write_bytes(b"console.log('new');\n\nconsole.log('tail');\n")
            diff_patch = review_patch.create_patch(before, after)
            full_patch = review_patch.create_patch(before, after, full_context=True)

            generated_reports: list[Path] = []
            try:
                # 逐语种渲染离线报告并核对关键结构与转义。
                for lang in open_review.SUPPORTED_LANGUAGES:
                    with patch("webbrowser.open", return_value=False):
                        result = open_pierre_diffs.open_comparison(
                            node,
                            diff_patch,
                            lang,
                            "Check <Title> & More",
                            original_path=root / "orig",
                            directory=True,
                            full_patch=full_patch,
                            limit_full_files=True,
                        )
                    self.assertEqual(result["status"], "generated")
                    report_path = Path(result["report"])
                    generated_reports.append(report_path)
                    html = report_path.read_text(encoding="utf-8")
                    self.assertIn(f'<html lang="{lang}">', html)
                    self.assertIn("Diff Review - Check &lt;Title&gt; &amp; More", html)
                    self.assertIn("Content-Security-Policy", html)
                    self.assertIn('id="review-data"', html)
                    self.assertIn('id="viewer-bundle"', html)

                # webbrowser.open 抛出异常时仍安全返回 generated 与有效报告路径。
                with patch("webbrowser.open", side_effect=webbrowser.Error("no browser")):
                    fallback = open_pierre_diffs.open_comparison(node, diff_patch, "en")
                self.assertEqual(fallback["status"], "generated")
                fallback_path = Path(fallback["report"])
                generated_reports.append(fallback_path)
                self.assertTrue(fallback_path.is_file())
            finally:
                for report_path in generated_reports:
                    report_path.unlink(missing_ok=True)

    def test_pierre_diffs_no_open_custom_output_and_no_changes(self) -> None:
        """
        验证 Pierre Diffs 的 --no-open、--output 独占落盘、不覆盖已有文件以及无差异行为。
        """
        node = self._require_pierre_node()
        with tempfile.TemporaryDirectory(prefix="diff-review-pierre-output-") as tmp:
            root = Path(tmp)
            before = root / "before.txt"
            after = root / "after.txt"
            before.write_bytes(b"hello\n")
            after.write_bytes(b"world\n")
            diff_patch = review_patch.create_patch(before, after)

            # 直接调用模块确认 open_browser=False 绝不触发 webbrowser.open。
            custom_html = root / "custom-review.html"
            with patch("webbrowser.open", side_effect=AssertionError("must not open browser")):
                result = open_pierre_diffs.open_comparison(
                    node,
                    diff_patch,
                    "zh-CN",
                    "Offline Check",
                    open_browser=False,
                    output_path=custom_html,
                )
            self.assertEqual(result["status"], "generated")
            self.assertEqual(Path(result["report"]).resolve(), custom_html.resolve())
            html = custom_html.read_text(encoding="utf-8")
            self.assertIn('<html lang="zh-CN">', html)
            self.assertIn("Diff Review - Offline Check", html)

            # 通过真实 CLI 验证 --no-open --output 落盘、拒绝覆盖与 no-changes 不建文件。
            cli_html = root / "cli-review.html"
            proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(before),
                    str(after),
                    "--viewer",
                    "pierre-diffs",
                    "--no-open",
                    "--output",
                    str(cli_html),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(cli_html.is_file())
            self.assertIn('"status": "generated"', proc.stdout)

            overwrite = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(before),
                    str(after),
                    "--no-open",
                    "--output",
                    str(cli_html),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(overwrite.returncode, 2)
            self.assertIn("--overwrite", overwrite.stderr)

            # 传入 --overwrite 后可替换已有离线 HTML 报告并写入新标题与内容。
            after_v2 = root / "after_v2.txt"
            after_v2.write_bytes(b"updated-world\n")
            replaced = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(before),
                    str(after_v2),
                    "--no-open",
                    "--output",
                    str(cli_html),
                    "--title",
                    "Updated HTML",
                    "--overwrite",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(replaced.returncode, 0, replaced.stderr)
            self.assertIn('"status": "generated"', replaced.stdout)
            replaced_html = cli_html.read_text(encoding="utf-8")
            self.assertIn("Diff Review - Updated HTML", replaced_html)
            self.assertIn("updated-world", replaced_html)

            same_file = root / "same.txt"
            same_file.write_bytes(b"hello\n")
            no_change_html = root / "none.html"
            same_proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(before),
                    str(same_file),
                    "--no-open",
                    "--output",
                    str(no_change_html),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(same_proc.returncode, 0, same_proc.stderr)
            self.assertIn('"status": "no-changes"', same_proc.stdout)
            self.assertFalse(no_change_html.exists())

            # no-changes 场景即便传入 --overwrite 也不改动已有 HTML 文件。
            existing_html = root / "keep-existing.html"
            existing_html.write_text("<!-- keep me -->\n", encoding="utf-8")
            same_overwrite_proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(before),
                    str(same_file),
                    "--no-open",
                    "--output",
                    str(existing_html),
                    "--overwrite",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(same_overwrite_proc.returncode, 0, same_overwrite_proc.stderr)
            self.assertIn('"status": "no-changes"', same_overwrite_proc.stdout)
            self.assertEqual(existing_html.read_text(encoding="utf-8"), "<!-- keep me -->\n")

    def test_pierre_diffs_windows_browser_handoff_wait(self) -> None:
        """
        验证 Pierre Diffs 仅在 Windows 且浏览器成功触发时执行短暂交接等待，跳过打开或打开失败时不等待。
        """
        node = self._require_pierre_node()
        with tempfile.TemporaryDirectory(prefix="diff-review-pierre-handoff-") as tmp:
            root = Path(tmp)
            before = root / "before.txt"
            after = root / "after.txt"
            before.write_bytes(b"before\n")
            after.write_bytes(b"after\n")
            diff_patch = review_patch.create_patch(before, after)

            # 浏览器触发成功时：Windows 执行一次交接等待，非 Windows 不等待。
            launched_html = root / "launched.html"
            with patch("webbrowser.open", return_value=True), patch("open_pierre_diffs.time.sleep") as sleep_mock:
                launched = open_pierre_diffs.open_comparison(
                    node,
                    diff_patch,
                    "en",
                    output_path=launched_html,
                )
            self.assertEqual(launched["status"], "launched")
            if os.name == "nt":
                sleep_mock.assert_called_once_with(open_pierre_diffs.BROWSER_HANDOFF_SECONDS)
            else:
                sleep_mock.assert_not_called()

            # 浏览器未能启动或显式跳过打开时，均不执行交接等待。
            fallback_html = root / "fallback.html"
            with patch("webbrowser.open", return_value=False), patch("open_pierre_diffs.time.sleep") as sleep_mock:
                fallback = open_pierre_diffs.open_comparison(
                    node,
                    diff_patch,
                    "en",
                    output_path=fallback_html,
                )
            self.assertEqual(fallback["status"], "generated")
            sleep_mock.assert_not_called()

            no_open_html = root / "no-open.html"
            with patch("open_pierre_diffs.time.sleep") as sleep_mock:
                generated = open_pierre_diffs.open_comparison(
                    node,
                    diff_patch,
                    "en",
                    open_browser=False,
                    output_path=no_open_html,
                )
            self.assertEqual(generated["status"], "generated")
            sleep_mock.assert_not_called()

    def test_pierre_diffs_falls_back_when_woff2_fonts_are_missing(self) -> None:
        """
        验证缺少随附 .woff2 字体文件时，render-pierre.mjs 能正常生成离线 HTML 并回退系统字体。
        """
        node = self._require_pierre_node()
        source_pkg = REPO_ROOT / "assets" / "pierre-diffs"
        with tempfile.TemporaryDirectory(prefix="diff-review-nofont-test-") as tmp:
            root = Path(tmp)
            before = root / "before.txt"
            after = root / "after.txt"
            before.write_bytes(b"old\n")
            after.write_bytes(b"new\n")
            diff_patch = review_patch.create_patch(before, after)

            # 复制 pierre-diffs 目录并排除 .woff2 与 node_modules，再挂接既有依赖目录以验证渲染回退。
            staged_pkg = root / "pierre-diffs"
            shutil.copytree(
                source_pkg,
                staged_pkg,
                ignore=shutil.ignore_patterns("node_modules", "*.woff2"),
            )
            linked_modules = staged_pkg / "node_modules"
            source_modules = source_pkg / "node_modules"
            if os.name == "nt":
                subprocess.run(
                    ["cmd", "/c", "mklink", "/J", str(linked_modules), str(source_modules)],
                    capture_output=True,
                    check=True,
                )
            else:
                os.symlink(source_modules, linked_modules)

            try:
                proc = subprocess.run(
                    [node, str(staged_pkg / "render-pierre.mjs"), "en", "No Fonts", "null"],
                    input=diff_patch,
                    capture_output=True,
                    check=False,
                )
            finally:
                # 在临时目录清理前先解除目录联接/符号链接，避免误删源 node_modules。
                if os.name == "nt":
                    if linked_modules.exists():
                        os.rmdir(linked_modules)
                else:
                    if linked_modules.is_symlink():
                        linked_modules.unlink()

            self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", errors="replace"))
            html = proc.stdout.decode("utf-8")
            self.assertIn("Diff Review - No Fonts", html)
            self.assertNotIn("@font-face", html)
            self.assertIn("system-ui, sans-serif", html)
            self.assertTrue((source_modules / "@pierre" / "diffs" / "package.json").is_file())

    def test_pierre_diffs_eol_metadata_toggle_and_zero_overhead_without_eol(self) -> None:
        """
        验证 Pierre Diffs 在无行尾变化时保持零多余字段，在存在行尾变化时内嵌徽标元信息、切换补丁与准确统计。
        """
        node = self._require_pierre_node()
        with tempfile.TemporaryDirectory(prefix="diff-review-pierre-eol-") as tmp:
            root = Path(tmp)

            # 1) 无行尾变化场景：#review-data 不含 eolChanges / altPatch，JSON 含统计但无 eol_changes。
            clean_before = root / "clean_before"
            clean_after = root / "clean_after"
            clean_before.mkdir()
            clean_after.mkdir()
            (clean_before / "app.py").write_bytes(b"v = 1\n")
            (clean_after / "app.py").write_bytes(b"v = 2\n")
            clean_html = root / "clean.html"
            clean_proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(clean_before),
                    str(clean_after),
                    "--viewer",
                    "pierre-diffs",
                    "--no-open",
                    "--output",
                    str(clean_html),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(clean_proc.returncode, 0, clean_proc.stderr)
            clean_payload = json.loads(clean_proc.stdout)
            self.assertEqual((clean_payload["files"], clean_payload["additions"], clean_payload["deletions"]), (1, 1, 1))
            self.assertNotIn("eol_changes", clean_payload)
            clean_data_match = re.search(
                r'<script type="application/json" id="review-data">(.*?)</script>',
                clean_html.read_text(encoding="utf-8"),
                re.DOTALL,
            )
            self.assertIsNotNone(clean_data_match)
            assert clean_data_match is not None
            clean_review_data = json.loads(clean_data_match.group(1))
            self.assertNotIn("eolChanges", clean_review_data)
            self.assertNotIn("altPatch", clean_review_data)

            # 2) 存在行尾变化场景（默认模式）：正文折叠行尾噪音，嵌入 eolChanges 与可解压的原始 altPatch。
            eol_before = root / "eol_before"
            eol_after = root / "eol_after"
            eol_before.mkdir()
            eol_after.mkdir()
            (eol_before / "main.py").write_bytes(b"a = 1\nb = 2\nc = 3\n")
            (eol_after / "main.py").write_bytes(b"a = 1\r\nb = 20\r\nc = 3\r\n")
            (eol_before / "pure.txt").write_bytes(b"p1\np2\n")
            (eol_after / "pure.txt").write_bytes(b"p1\r\np2\r\n")

            norm_html = root / "norm.html"
            norm_proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(eol_before),
                    str(eol_after),
                    "--viewer",
                    "pierre-diffs",
                    "--language",
                    "zh-CN",
                    "--no-open",
                    "--output",
                    str(norm_html),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(norm_proc.returncode, 0, norm_proc.stderr)
            norm_payload = json.loads(norm_proc.stdout)
            self.assertEqual((norm_payload["files"], norm_payload["additions"], norm_payload["deletions"]), (2, 1, 1))
            self.assertEqual(len(norm_payload["eol_changes"]), 2)

            norm_data_match = re.search(
                r'<script type="application/json" id="review-data">(.*?)</script>',
                norm_html.read_text(encoding="utf-8"),
                re.DOTALL,
            )
            self.assertIsNotNone(norm_data_match)
            assert norm_data_match is not None
            norm_review_data = json.loads(norm_data_match.group(1))
            self.assertTrue(norm_review_data["initialIgnoreEol"])
            self.assertIn('["main.py","main.py"]', norm_review_data["eolChanges"])
            self.assertIn('["pure.txt","pure.txt"]', norm_review_data["eolChanges"])
            self.assertTrue(norm_review_data["eolChanges"]['["pure.txt","pure.txt"]']["eolOnly"])
            raw_from_alt = gzip.decompress(base64.b64decode(norm_review_data["altPatch"])).decode("utf-8")
            self.assertIn("+a = 1\r\n", raw_from_alt)
            self.assertIn("+p1\r\n", raw_from_alt)

            # 3) --exact-eol 模式：初始保留原始行尾差异，initialIgnoreEol=False 且 altPatch 为规范化补丁。
            exact_html = root / "exact.html"
            exact_proc = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    str(SCRIPTS_DIR / "open_review.py"),
                    str(eol_before),
                    str(eol_after),
                    "--viewer",
                    "pierre-diffs",
                    "--exact-eol",
                    "--no-open",
                    "--output",
                    str(exact_html),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(exact_proc.returncode, 0, exact_proc.stderr)
            exact_payload = json.loads(exact_proc.stdout)
            self.assertEqual((exact_payload["files"], exact_payload["additions"], exact_payload["deletions"]), (2, 5, 5))
            exact_data_match = re.search(
                r'<script type="application/json" id="review-data">(.*?)</script>',
                exact_html.read_text(encoding="utf-8"),
                re.DOTALL,
            )
            self.assertIsNotNone(exact_data_match)
            assert exact_data_match is not None
            exact_review_data = json.loads(exact_data_match.group(1))
            self.assertFalse(exact_review_data["initialIgnoreEol"])
            clean_from_alt = gzip.decompress(base64.b64decode(exact_review_data["altPatch"])).decode("utf-8")
            self.assertNotIn("-a = 1\n", clean_from_alt)
            self.assertIn("-b = 2\n+b = 20\n", clean_from_alt)

            # 4) 验证 Node 下 @pierre/diffs 可正常解析规范化与备用补丁（含仅行尾变更的 0-hunk 文件）。
            parse_check = (
                "import { parsePatchFiles } from './assets/pierre-diffs/node_modules/@pierre/diffs/dist/index.js';"
                "const data = JSON.parse(process.argv[1]);"
                "for (const p of data) {"
                "  const files = parsePatchFiles(p, { throwOnError: true }).flatMap((e) => e.files);"
                "  if (files.length !== 2) throw new Error('Unexpected file count: ' + files.length);"
                "}"
            )
            parse_proc = subprocess.run(
                [node, "--input-type=module", "-e", parse_check, json.dumps([norm_review_data["patch"], raw_from_alt, clean_from_alt])],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(parse_proc.returncode, 0, parse_proc.stderr)


if __name__ == "__main__":
    unittest.main()
