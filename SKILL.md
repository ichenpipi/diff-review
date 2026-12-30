---
name: diff-review
license: MIT
compatibility: "Requires Python 3.8+ (standard library only); optional Git, Node.js 22+, Beyond Compare, or VS Code 1.96+ depending on viewer"
metadata:
  author: ichenpipi
  version: "1.2.0"
description: >-
  Show diffs for human review. Use when asked to see what would change,
  see exactly what changed, compare versions of files or directories,
  share an offline HTML diff, or export a Markdown diff or Git patch.
  适用于查看拟议改动、查看具体改了哪里、打开差异对比、
  比较文件或目录版本、分享离线 HTML 差异报告，或导出 Markdown 差异与补丁。
---

# Diff review

Compare two verifiable snapshots: `Before` (baseline) and `After` (proposed or updated version). Communicate results in the user's language. Use Python 3.8+ (`python3` or `py -3` if needed).

## Prepare the snapshots

1. Confirm `Before`: use working-tree contents at proposal start (including local edits), or the saved pre-change snapshot / user-specified version for applied changes. Report unverifiable baselines.
2. Stage `Before` and `After` in a temporary directory: two files for one file, or two directories with only in-scope files at matching relative paths (new files only in `After`; deleted only in `Before`).
3. Build `After` from the reviewed change. If starting from a patch, check and apply it on a temporary copy and verify it matches the proposal scope.
4. Preserve exact bytes and line endings via binary copies taken before editing. On Windows repos with `core.autocrlf=true`, do not write LF `git show` output into `Before` against CRLF working-tree files in `After`.

Edit only snapshots in the review directory.

## Check the After snapshot

Record `After` before presenting a proposal and keep the returned manifest path:

```sh
python -B "<skill directory>/scripts/review_after.py" record "<After path>"
```

Wait for user approval before modifying original files. Check the on-disk snapshot before updating `After` from feedback or applying the proposal:

```sh
python -B "<skill directory>/scripts/review_after.py" check "<manifest path>"
```

- `unchanged`: snapshot matches the displayed proposal.
- `changed`: lists added, deleted, and modified files and returns a Git patch from the displayed proposal to current `After`; read it before incorporating user edits.
- Record a new manifest for updated proposals; reuse the manifest when reopening the same proposal. Apply the user-approved version.

## Reuse the review view

- Record snapshot paths and the view locator (e.g., report path). On repeat requests for the same review, return to the existing view if open and matching.
- On revisions, reuse snapshot paths and the confirmed `Before` baseline; update `After` (and file scope if changed) from that baseline.
- Refresh per the viewer guide and verify paths and diffs; reopen if closed or stale (or pass `--overwrite` when refreshing a fixed `--output`, `--patch-file`, or `--markdown-file` path), or switch if the user requests another viewer.

## Open a comparison

Pass `Before` first and `After` second (two distinct files or two distinct directories):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --viewer "<viewer>"
```

Use the user's viewer choice. Prefer Pierre Diffs for remote or mobile review (single offline HTML). Otherwise try viewers in order with explicit `--viewer`, filtering to viewers supporting needed features, and read the relevant guide.

| Viewer | `--viewer` | Opens in | Optional arguments |
| --- | --- | --- | --- |
| [Pierre Diffs](references/pierre-diffs.md) / [简体中文](references/pierre-diffs.zh-CN.md) | `pierre-diffs` | Browser (offline HTML report) | `--title`, `--language`, `--original-path`, `--include-full-files`, `--diff-only`, `--no-open`, `--output`, `--overwrite`, `--exact-eol` |
| [difit](references/difit.md) / [简体中文](references/difit.zh-CN.md) | `difit` | Local server and browser | `--wait`, `--exact-eol` |
| [Beyond Compare](references/beyond-compare.md) / [简体中文](references/beyond-compare.zh-CN.md) | `beyond-compare` | Desktop application | `--title`, `--executable`, `--wait` |
| [VS Code](references/vscode.md) / [简体中文](references/vscode.zh-CN.md) | `vscode` | Editor window | `--title`, `--executable`, `--wait` |

- **Dependencies & fallback**: For missing web-viewer npm dependencies, run the guide's install command in the skill directory and retry. Use bundled viewers per guides and existing system installs. If unavailable, explain why and fall back only if the user did not pick a viewer.
- **Line endings & counts**: `pierre-diffs`, `difit`, and `--markdown-file` collapse CRLF/LF-only noise by default while listing EOL-only files and reporting transitions in `eol_changes` (`--exact-eol` keeps byte-exact hunks). Verify `files`, `additions`, `deletions`, and unexpected `eol_changes` before presenting.
- **Verification & process lifetime**: Verify paths and diffs per the guide; exit code `0` or `launched` alone does not prove a window stayed open. Keep the viewer order above in child-reaping environments: run `pierre-diffs` normally with a desktop browser and always return `report` (`--no-open` only when no browser or file-only); run `difit`, `beyond-compare`, or `vscode` with `--wait` in a background/daemon command; or export below.

Read [Arguments and modes](references/arguments-and-modes.md) for the full CLI argument reference, per-mode output behavior, remote sharing, and child-reaping (`KILL_ON_JOB_CLOSE`) details. Run `-h` or `--help` for usage.

## Export a patch without a viewer

Export a byte-exact Git patch to an accessible file outside both snapshots (pass `--overwrite` to replace an existing regular file):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "<output path>/review.patch"
```

Returns `generated`, patch path, counts (plus `eol_changes`), or `no-changes`. Attach or share the path; if Git is missing, explain why and share snapshot paths.

## Export a Markdown diff without a viewer

Export a per-file GFM unified diff to a file outside both snapshots (pass `--overwrite` to replace an existing regular file):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "<output path>/review.md" --title "<review title>"
```

Returns `generated`, `markdown` path, counts (plus `eol_changes`), or `no-changes`. Collapses CRLF/LF noise by default (`--exact-eol` preserves raw hunks). If Git is missing, explain why and share snapshot paths. See [Arguments and modes](references/arguments-and-modes.md) for details.
