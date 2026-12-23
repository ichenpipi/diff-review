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

Compare two verifiable snapshots. `Before` is the review baseline. `After` is the proposed or updated version. Use the user's language when communicating results.

Use Python 3.8 or later for the commands below. Substitute `python3` or `py -3` if needed on your system.

## Prepare the snapshots

1. Confirm the baseline. For a proposal, use the working-tree contents from the start of the proposal, including existing local edits. For changes already applied, use the saved pre-change snapshot or the version the user specifies. Report any baseline you cannot verify.
2. Prepare `Before` and `After` in a temporary directory. For one file, pass two files. For multiple files, use directories containing only the files in scope and keep their relative paths. Put new files only in `After` and deleted files only in `Before`.
3. Build `After` from the reviewed change. If you have only a patch, check that it applies to a temporary copy, apply it there, then verify the result. Match the snapshot contents to the scope of the proposal.
4. Preserve exact file bytes and line endings when building snapshots. Prefer direct binary copies of the original working-tree files taken before editing. On Windows repositories using `core.autocrlf=true`, do not write raw LF output from `git show` into `Before` while copying CRLF working-tree files into `After` without matching line endings.

Make edits in the review directory on the snapshots only.

## Check the After snapshot

For a proposal, record the `After` you are about to show. Keep the returned manifest path with the review paths.

```sh
python -B "<skill directory>/scripts/review_after.py" record "<After path>"
```

After showing a proposal, wait for the user's approval before applying it to the original files. Check the on-disk snapshot before updating `After` in response to feedback or applying the approved proposal.

```sh
python -B "<skill directory>/scripts/review_after.py" check "<manifest path>"
```

- `unchanged` means the paths and file contents match the displayed proposal.
- `changed` lists added, deleted, and modified files and returns a patch from the displayed proposal to the current `After`. Read the patch before deciding how to incorporate the user's edits. Patch generation requires Git.
- Record a new manifest when presenting an updated proposal. Reuse the original manifest when reopening the same proposal. Apply the version the user approved.

## Reuse the review view

- Record the snapshot paths and how to find the view, such as its report path. On later requests for the same review, find the existing view first. Return to it if the contents match and it is still open.
- When a proposal changes, reuse the snapshot paths and keep the confirmed `Before` baseline. Update `After` for this revision. If the file scope changes, update the snapshots using the same baseline.
- Follow the viewer guide to refresh the view. Verify the paths and the new differences. If the view is closed or cannot load the update, reopen the same snapshots in that viewer. Use the user's choice if they request a different viewer.

## Open a comparison

Pass `Before` first and `After` second. Use two different paths of the same type, either files or directories.

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --viewer "<viewer>"
```

Use the viewer the user specifies. For remote or mobile review, prefer Pierre Diffs. It packages the review in one offline HTML file. In other cases, try viewers in the order below, passing each name explicitly with `--viewer`. When the review needs a specific feature, try only viewers that provide it. Read the relevant guide from this skill directory.

| Viewer | `--viewer` | Opens in | Optional arguments |
| --- | --- | --- | --- |
| [Pierre Diffs](references/pierre-diffs.md) / [简体中文](references/pierre-diffs.zh-CN.md) | `pierre-diffs` | Browser with a shareable offline HTML report | `--title`, `--language`, `--original-path`, `--include-full-files`, `--diff-only`, `--no-open`, `--output`, `--exact-eol` |
| [difit](references/difit.md) / [简体中文](references/difit.zh-CN.md) | `difit` | Local server and browser | `--wait`, `--exact-eol` |
| [Beyond Compare](references/beyond-compare.md) / [简体中文](references/beyond-compare.zh-CN.md) | `beyond-compare` | Desktop application | `--title`, `--executable`, `--wait` |
| [VS Code](references/vscode.md) / [简体中文](references/vscode.zh-CN.md) | `vscode` | Editor window | `--title`, `--executable`, `--wait` |

- If a web viewer reports missing npm dependencies, check its system requirements in the guide. Run the documented install command in the skill directory, then retry the same viewer.
- Run any bundled viewer that needs no installation according to its guide. Use existing system installations of Beyond Compare, VS Code, Git, Node.js, and npm.
- If the current viewer is still unavailable, explain why. Try the next eligible viewer only when the user did not specify one.

Pierre Diffs and difit display the Git patch between the snapshots. They identify binary changes by status. Pierre Diffs, difit, and VS Code directory comparisons return `no-changes` when the snapshots match.

For CRLF/LF line-ending differences, Pierre Diffs, difit, and `--markdown-file` collapse line-ending-only noise in diff hunks by default while keeping pure line-ending-only files in the list and reporting every transition (such as `LF -> CRLF`) in viewer badges/notes and in the JSON `eol_changes` field; pass `--exact-eol` to keep byte-exact CRLF/LF hunks. Patch-based modes (`pierre-diffs`, `difit`, `--patch-file`, `--markdown-file`) return `files`, `additions`, and `deletions` (plus `eol_changes` when present). Check those counts and any unexpected `eol_changes` before presenting the review so accidental snapshot line-ending mismatches are fixed immediately.

After opening a viewer, use its guide to verify the paths and differences. Do not assume that a zero exit code or a `launched` status alone proves an interactive window stayed open. In execution environments that terminate child processes when a command exits (such as a Windows Job Object with `KILL_ON_JOB_CLOSE` or a process-group/cgroup reaper), keep the viewer order above instead of skipping web viewers for a desktop app:

- For `pierre-diffs`, run it normally when a desktop browser is available so it writes the offline HTML report and asks the default browser to open it, and always include the returned `report` path in your reply in case a cold-started browser was terminated or handoff did not complete. Pass `--no-open` (optionally with `--output "<output path>/review.html"`) only when no browser is available, launching a browser is unwanted, or you only need a file to share.
- For `difit`, `beyond-compare`, or `vscode`, pass `--wait` inside a host background or daemon command so the host keeps the process alive until review ends; the script prints and flushes one JSON line as soon as the viewer starts, then blocks until it closes.
- Export a Markdown diff (`--markdown-file`) or Git patch (`--patch-file`) when no usable viewer is available or when the client renders Markdown natively.

For remote review, attach the Pierre Diffs HTML report if the host supports attachments. Otherwise provide an accessible report path. A `generated` status means the HTML is ready to share. If you cannot provide a report or verify an interactive comparison, explain the limitation and follow the export steps below.

## Export a patch without a viewer

If a patch is the intended output, or the environment cannot provide a usable viewer or HTML report, export the patch with Git. Choose a new file outside both snapshots that the user can access. The script always writes a byte-exact Git patch and returns `generated`, the patch path, `files`, `additions`, `deletions` (plus `eol_changes` when line endings changed), or `no-changes` when the snapshots match. For binary files, the patch records a change marker.

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "<output path>/review.patch"
```

If the host supports file attachments, attach the patch. Otherwise share its accessible path. If Git is missing, explain why patch export is unavailable and provide the snapshot paths.

## Export a Markdown diff without a viewer

When the client renders Markdown natively (such as an IDE preview or Markdown artifact) or cannot open an interactive viewer, export a per-file GFM Markdown diff with Git. Choose a new file outside both snapshots. The script returns `generated`, the `markdown` path, and `files`, `additions`, and `deletions` counts, or `no-changes` when the snapshots match.

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "<output path>/review.md" --title "<review title>"
```

Each file appears in a summary table and its own section with a clean unified `diff` code block (dynamic backtick fences prevent conflicts with Markdown diffs). Binary changes, empty additions or deletions, pure renames, file mode changes, and line-ending changes are noted clearly without empty code blocks. CRLF/LF noise is collapsed by default while keeping line-ending transitions visible; pass `--exact-eol` to preserve raw line-ending hunks. If Git is missing, explain why Markdown export is unavailable and provide the snapshot paths.

## Viewer arguments

| Argument | Purpose |
| --- | --- |
| `--title "<review title>"` | Display a title in a supported viewer (`pierre-diffs`, `beyond-compare`, `vscode`) or as the top heading in `--markdown-file`. Use the title the user gives you. |
| `--executable "<executable path>"` | Use a specific desktop executable. Pair this with `--viewer beyond-compare` or `--viewer vscode`. |
| `--language <language>` | Set the initial language of a Pierre Diffs report. Supports 10 languages: `en` (default), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`. Common regional tags and aliases (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `pt-BR`, etc.) normalize automatically. |
| `--original-path "<original project path>"` | Enable copying original absolute paths in Pierre Diffs. For one file, pass its original path. For a directory, pass the corresponding original directory. |
| `--include-full-files` | Embed all changed text files in the Pierre Diffs report, bypassing the default full-file size budget. |
| `--diff-only` | Include the diff and its usual context in Pierre Diffs. |
| `--no-open` | Generate the Pierre Diffs offline HTML report without launching a browser (`status: "generated"`). |
| `--output "<output path>"` | Write the Pierre Diffs offline HTML report to a specific new file outside both snapshots. |
| `--wait` | Keep `difit`, `beyond-compare`, or `vscode` running in the foreground after flushing the launch JSON until the review finishes. Not supported with `pierre-diffs`. |
| `--exact-eol` | Keep byte-exact CRLF/LF line-ending differences in diff hunks for `pierre-diffs` (starts with the **Ignore line endings** toggle off), `difit`, or `--markdown-file`. Not supported with `--patch-file` (always byte-exact) or desktop viewers. |

Run `-h` or `--help` for command usage.
