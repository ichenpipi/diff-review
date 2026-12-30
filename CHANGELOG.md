# Changelog

All notable changes to `diff-review` are documented in this file.

## [1.2.0] - 2026-12-30

### Added

- Added `--no-open` and `--output <PATH>` to `open_review.py` and `open_pierre_diffs.py` so Pierre Diffs can generate an offline HTML report to a chosen path without launching a browser (`status: "generated"`).
- Added `--overwrite` and a shared safe file-output helper (`scripts/review_output.py`) for `--output`, `--patch-file`, and `--markdown-file`: replaces existing regular files atomically via a sibling temporary file (preserving POSIX permissions or honoring `umask`), refuses symlinks, directories, non-regular files, and paths inside either snapshot, leaves existing targets untouched on `no-changes`, and improves the default `FileExistsError` message to suggest `--overwrite` or a new path.
- Added `--wait` foreground blocking mode for `difit`, `beyond-compare` (automatically enabling `/solo` on Windows and `-solo` on macOS/Linux), and `vscode` (running directly in the foreground without a detached helper so temporary launch directories always clean up) to pair cleanly with host background or daemon tasks in execution environments that reap child processes on command exit.
- Added `--markdown-file <PATH>` export mode (`scripts/review_markdown.py`) with optional `--title` to render GFM-compliant, per-file clean unified Markdown diffs with dynamic backtick fences, binary/empty/rename/mode/line-ending summaries, and file/line counts in JSON output.
- Added cross-platform line-ending (CRLF/LF/Mixed) detection and lossless normalization in `scripts/review_patch.py`, plus `--exact-eol` in `scripts/open_review.py`: `pierre-diffs`, `difit`, and `--markdown-file` collapse CRLF/LF noise by default while preserving trailing-newline differences and keeping pure line-ending-only files visible; `--patch-file` always writes a byte-exact Git patch; all patch-based modes return `files`, `additions`, `deletions`, and conditional `eol_changes` in JSON output.
- Added line-ending transition badges (such as `LF → CRLF`), a conditional sidebar **Line endings** file count, and a conditional **Ignore line endings** toggle in Pierre Diffs Display Settings (backed by a lazily decompressed gzipped alternate patch and localized across all 10 languages), with zero extra payload or controls when no line-ending changes exist.
- Added automated unit tests covering the new CLI validation matrix, output path guards, `--overwrite` atomic replacement and safety guards, Pierre Diffs `--no-open`/`--output`, Windows browser handoff wait, `--wait` startup/cleanup flows, Markdown diff export edge cases, and line-ending detection/normalization/UI toggle data.

### Changed

- Updated `open_pierre_diffs.py` to pause briefly on Windows after `webbrowser.open()` so single-instance browser URL handoff can finish before command exit; updated `open_difit.py`, `open_beyond_compare.py`, and `open_vscode.py` to perform brief startup and handoff checks instead of blindly returning `launched` when a viewer crashes immediately, standardized `"status": "launched"` across viewers, and prevented `--output`, `--patch-file`, and `--markdown-file` from writing inside either snapshot directory.
- Split detailed CLI argument descriptions, mode-specific output rules, remote sharing guidance, and child-reaping (`KILL_ON_JOB_CLOSE`) details out of `SKILL.md` into `references/arguments-and-modes.md` to keep `SKILL.md` concise.
- Updated `SKILL.md`, `references/arguments-and-modes.md`, all bilingual viewer guides (`references/*.md`), `README.md`, and localized `docs/README.*.md` files with guidance for child-reaping execution environments, Windows snapshot line-ending preservation, `--wait`, `--no-open`/`--output`, `--overwrite`, `--markdown-file`, and `--exact-eol`, and bumped both `SKILL.md` metadata version and `assets/vscode-review/package.json` to `1.2.0`.

## [1.1.1] - 2026-12-13

### Fixed

- Allowed `assets/pierre-diffs/render-pierre.mjs` to skip missing `.woff2` font files (`ENOENT`) and fall back to the CSS system font stack instead of failing when distributed through platforms that strip binary assets.

## [1.1.0] - 2026-12-13

### Added

- Added 10-language support (`en`, `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`) for Pierre Diffs reports across CLI `--language` normalization, HTML loading/error states, UI chrome, and `@pierre/diffs` ICU plural messages (`assets/pierre-diffs/review-locales.mjs`).
- Moved `README.zh-CN.md` to `docs/README.zh-CN.md` and added localized READMEs for `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, and `ru`.
- Added redesigned skill icons (`assets/logo.svg` and 256px transparent `assets/logo.png`) and updated `assets/pierre-diffs/review-mark.svg` to match.
- Added `.gitattributes`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SKILL.md` frontmatter metadata (`compatibility`, `metadata.author`, `metadata.version`), a cross-platform `tests/` suite, and `.github/workflows/test.yml` CI.

### Changed

- Replaced hardcoded Chinese labels in `assets/pierre-diffs/review-pierre.mjs` (`(文件)`) and `assets/vscode-review/extension.js` (`Diff 审阅` and fullwidth parentheses) with localized or locale-neutral text, aligned `review_after.py` / `open_beyond_compare.py` CLI help and `assets/pierre-diffs/licenses/README.md` in English, and bumped `assets/vscode-review/package.json` to `1.1.0`.
- Updated identical VS Code directory comparisons to return `no-changes` instead of exiting with an error, and made `open_review.py` reject incompatible viewer and `--patch-file` flag combinations upfront.

### Fixed

- Isolated `review_patch.create_patch()` from `.gitattributes`, global/system Git config, and inherited `GIT_*` environment variables, reported missing Git clearly, handled files named `-` and non-UTF-8 POSIX paths, prevented double slashes when stripping Windows drive-root paths, and escaped control characters using Git C-quoting rules.
- Fixed `open_vscode.py` macOS wrapper resolution, added atomic `result.json` writes with Windows lock retries, checked for broken symlinks, and made temporary directory cleanup restore owner write permissions recursively before removal across POSIX and Windows.
- Restricted automatic viewer fallback in `open_review.py` to viewers that support the requested options, mapped `webbrowser.open()` errors to `status: "generated"`, ignored empty `ProgramFiles*` environment variables, cleaned up partial temp files on write failures, tightened Node version parsing, and fixed the dead Beyond Compare help link in `references/beyond-compare.md`.
- Added `~` path expansion, manifest validation, single-file case-only rename detection, and broken-symlink checks to `review_after.py`.
- Added `aria-describedby` to Pierre Diffs theme-picker buttons, guarded `stopHeaderFocus` against non-`Element` targets, and made active copy and full-file error messages re-translate when switching languages.

## [1.0.0] - 2026-11-29

### Added

- Initial release of `diff-review` with snapshot comparison workflow (`SKILL.md`, `scripts/open_review.py`, `scripts/review_after.py`, `scripts/review_patch.py`), Pierre Diffs offline HTML report generator, difit, Beyond Compare, VS Code integration, and Git patch export.
