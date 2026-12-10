# Contributing to diff-review

Contributions are welcome, especially new language packs, viewer improvements, and cross-platform fixes.

## Core design principles

- Keep `scripts/*.py` on Python 3.8+ standard library modules with no third-party Python dependencies.
- Keep `SKILL.md`, `LICENSE`, `scripts/`, `references/`, and `assets/` working as a self-contained skill directory.
- Exclude grammars or assets with incompatible licenses from Pierre Diffs offline reports, and document third-party notices in `assets/pierre-diffs/licenses/`.
- Preserve UTF-8 encoding, LF line endings (`.gitattributes`), and compatibility across Linux, macOS, and Windows.

## Adding a new language to Pierre Diffs

All 10 built-in languages are defined in `assets/pierre-diffs/review-locales.mjs`:

1. Add the canonical BCP-47 language code to `SUPPORTED_LANGUAGES`, `LOADING_LABELS`, `LOAD_ERRORS`, `UI_MESSAGES`, `DIFF_MESSAGES`, and `normalizeLanguage()` in `assets/pierre-diffs/review-locales.mjs`.
2. Add the corresponding `<option>` element to `#report-language` in `assets/pierre-diffs/review-pierre.html`.
3. Add the language code and regional aliases to `SUPPORTED_LANGUAGES` and `normalize_language()` in `scripts/open_review.py`.
4. Update the language lists and switchers in `SKILL.md`, `references/pierre-diffs.md`, `references/pierre-diffs.zh-CN.md`, `README.md`, and `docs/README.*.md`, then add a localized README at `docs/README.<lang>.md`.

## Verifying changes locally

1. Install web viewer dependencies if you want to run the Pierre Diffs rendering and locale tests:

   ```sh
   npm ci --ignore-scripts --prefix assets/pierre-diffs
   ```

2. Run the automated test suite:

   ```sh
   python -B -m unittest discover -s tests -v
   ```

   Use `python3` on macOS/Linux if `python` is not mapped to Python 3. Set `DIFF_REVIEW_REQUIRE_PIERRE=1` to fail instead of skipping if Pierre Diffs npm dependencies are missing.
3. Make sure `node_modules/` and `__pycache__/` are not committed before opening a pull request.
