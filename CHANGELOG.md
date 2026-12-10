# Changelog

All notable changes to `diff-review` are documented in this file.

## [Unreleased]

### Added

- **10-language support for Pierre Diffs reports**: added `en`, `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, and `ru` across CLI `--language` normalization, HTML loading/error states, toolbar/sidebar/settings UI, and `@pierre/diffs` ICU plural messages (`assets/pierre-diffs/review-locales.mjs`).
- **10-language README documentation**: moved `README.zh-CN.md` to `docs/README.zh-CN.md` and added `docs/README.zh-TW.md`, `docs/README.ja.md`, `docs/README.ko.md`, `docs/README.es.md`, `docs/README.fr.md`, `docs/README.de.md`, `docs/README.pt.md`, and `docs/README.ru.md`.
- **Redesigned skill and report icons**: added `assets/logo.svg` and 256px transparent `assets/logo.png`, and refreshed `assets/pierre-diffs/review-mark.svg` to match.
- **Repository documentation and line-ending policy**: added `.gitattributes`, `CHANGELOG.md`, `CONTRIBUTING.md`, and updated `SKILL.md` frontmatter metadata.

### Changed

- **Localized file-tree collision tag and VS Code default title**: replaced hardcoded Chinese strings in `assets/pierre-diffs/review-pierre.mjs` (`(文件)`) and `assets/vscode-review/extension.js` (`Diff 审阅` / fullwidth parentheses) with localized / locale-neutral labels.

## [1.0.0] - 2026-11-29

### Added

- Initial release of `diff-review` with snapshot comparison workflow (`SKILL.md`, `scripts/open_review.py`, `scripts/review_after.py`, `scripts/review_patch.py`), Pierre Diffs offline HTML report generator, difit, Beyond Compare, VS Code integration, and Git patch export.
