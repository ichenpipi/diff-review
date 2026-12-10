# Contributing to diff-review

Contributions are welcome, especially new language packs, viewer improvements, and cross-platform fixes.

## Core Design Principles

- **Standard-library Python scripts**: keep `scripts/*.py` on Python 3.8+ standard library modules with zero third-party Python dependencies.
- **Self-contained skill directory**: keep `SKILL.md`, `LICENSE`, `scripts/`, `references/`, and `assets/` working as a standalone skill directory.
- **License hygiene for offline HTML reports**: do not bundle grammars or assets with incompatible licenses into Pierre Diffs offline reports; document third-party notices in `assets/pierre-diffs/licenses/`.
- **Cross-platform safety**: preserve UTF-8 encoding, LF line endings (`.gitattributes`), and compatibility across Linux, macOS, and Windows.

## Adding a New Language to Pierre Diffs

All 10 built-in languages are defined in `assets/pierre-diffs/review-locales.mjs`:

1. Add the canonical BCP-47 language code to `SUPPORTED_LANGUAGES`, `LOADING_LABELS`, `LOAD_ERRORS`, `UI_MESSAGES`, `DIFF_MESSAGES`, and `normalizeLanguage()` in `assets/pierre-diffs/review-locales.mjs`.
2. Add the corresponding `<option>` element to `#report-language` in `assets/pierre-diffs/review-pierre.html`.
3. Add the language code and regional aliases to `SUPPORTED_LANGUAGES` and `normalize_language()` in `scripts/open_review.py`.
4. Update the language list in `SKILL.md`, `references/pierre-diffs.md`, `references/pierre-diffs.zh-CN.md`, `README.md`, and the language switchers / supported language lists across `docs/README.*.md`, and add a localized README under `docs/README.<lang>.md`.

## Verifying Changes Locally

1. Install web viewer dependencies if needed:

   ```sh
   npm ci --ignore-scripts --prefix assets/pierre-diffs
   ```

2. Run `scripts/open_review.py` and `scripts/review_after.py` against temporary snapshots to confirm diff generation, full-file embedding, language switching, and patch export.
3. Make sure `node_modules/` and `__pycache__/` are not committed before opening a pull request.
