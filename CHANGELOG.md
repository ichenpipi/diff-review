# Changelog

All notable changes to `diff-review` are documented in this file.

## [1.1.0] - 2026-12-10

### Added

- **10-language support for Pierre Diffs reports**: added `en`, `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, and `ru` across CLI `--language` normalization, HTML loading/error states, toolbar/sidebar/settings UI, and `@pierre/diffs` ICU plural messages (`assets/pierre-diffs/review-locales.mjs`).
- **10-language README documentation**: moved `README.zh-CN.md` to `docs/README.zh-CN.md` and added `docs/README.zh-TW.md`, `docs/README.ja.md`, `docs/README.ko.md`, `docs/README.es.md`, `docs/README.fr.md`, `docs/README.de.md`, `docs/README.pt.md`, and `docs/README.ru.md`.
- **Redesigned skill and report icons**: added `assets/logo.svg` and 256px transparent `assets/logo.png`, and refreshed `assets/pierre-diffs/review-mark.svg` to match.
- **Repository documentation and line-ending policy**: added `.gitattributes`, `CHANGELOG.md`, `CONTRIBUTING.md`, and updated `SKILL.md` frontmatter metadata.

### Changed

- **Localized file-tree collision tag and VS Code default title**: replaced hardcoded Chinese strings in `assets/pierre-diffs/review-pierre.mjs` (`(文件)`) and `assets/vscode-review/extension.js` (`Diff 审阅` / fullwidth parentheses) with localized / locale-neutral labels.
- **Consistent `no-changes` and CLI flag validation**: identical VS Code directory comparisons now return `no-changes` instead of exiting with an error, and `open_review.py` rejects incompatible viewer/patch flag combinations upfront.

### Fixed

- **Git availability and Windows cross-drive patch stripping**: `review_patch.create_patch()` now reports missing Git cleanly, overrides `diff.suppressBlankEmpty=false`, strips Windows drive-root paths without doubling slashes, and escapes control characters per Git C-quoting rules.
- **Cross-platform launcher and snapshot robustness**: hardened `open_vscode.py` macOS wrapper resolution, atomic `result.json` writes, broken-symlink checks, and Windows read-only/retry cleanup; restricted automatic viewer fallback to viewers that support requested options; ignored empty `ProgramFiles*` environment variables; added `~` expansion, manifest validation, and broken-symlink detection to `review_after.py`; cleaned up partial temp outputs on write failures; hardened Node version parsing; and fixed the broken Beyond Compare help link in `references/beyond-compare.md`.
- **Pierre Diffs accessibility and dynamic error re-translation**: added `aria-describedby` to theme-picker buttons, guarded `stopHeaderFocus` against non-`Element` targets, and ensured active copy/full-file error messages re-translate when switching languages.

## [1.0.0] - 2026-11-29

### Added

- Initial release of `diff-review` with snapshot comparison workflow (`SKILL.md`, `scripts/open_review.py`, `scripts/review_after.py`, `scripts/review_patch.py`), Pierre Diffs offline HTML report generator, difit, Beyond Compare, VS Code integration, and Git patch export.
