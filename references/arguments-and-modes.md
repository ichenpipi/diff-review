# Arguments, modes, and runtime details

This reference supplements [SKILL.md](../SKILL.md) with the complete CLI argument table, mode-specific output behavior, remote sharing rules, and child-process lifetime handling. Run `open_review.py -h` or `--help` for command usage.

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
| `--output "<output path>"` | Write the Pierre Diffs offline HTML report to a specific file outside both snapshots. Fails if the target already exists unless `--overwrite` is passed. |
| `--overwrite` | Allow replacing an existing regular file at `--output`, `--patch-file`, or `--markdown-file` via atomic replacement in the same directory. Refuses symlinks, directories, and paths inside either snapshot, and leaves existing files untouched on `no-changes`. |
| `--wait` | Keep `difit`, `beyond-compare`, or `vscode` running in the foreground after flushing the launch JSON until the review finishes. Not supported with `pierre-diffs`. |
| `--exact-eol` | Keep byte-exact CRLF/LF line-ending differences in diff hunks for `pierre-diffs` (starts with the **Ignore line endings** toggle off), `difit`, or `--markdown-file`. Not supported with `--patch-file` (always byte-exact) or desktop viewers. |

## Mode-specific behavior

### Viewer availability and dependencies

- If a web viewer reports missing npm dependencies, check its system requirements in the viewer guide, run the documented install command in the skill directory, then retry the same viewer.
- Run any bundled viewer that needs no installation according to its guide. Use existing system installations of Beyond Compare, VS Code, Git, Node.js, and npm.
- If the current viewer is still unavailable, explain why. Try the next eligible viewer only when the user did not specify one.

### Patch-based viewers (`pierre-diffs`, `difit`) and `no-changes`

- Pierre Diffs and difit display the Git patch between the snapshots and identify binary changes by status.
- Pierre Diffs, difit, and VS Code directory comparisons return `no-changes` when the snapshots match.
- Patch-based modes (`pierre-diffs`, `difit`, `--patch-file`, `--markdown-file`) return `files`, `additions`, and `deletions` (plus `eol_changes` when present). Check those counts and any unexpected `eol_changes` before presenting the review so accidental snapshot line-ending mismatches are fixed immediately.

### CRLF/LF line-ending handling

- By default, `pierre-diffs`, `difit`, and `--markdown-file` collapse line-ending-only noise in diff hunks while keeping pure line-ending-only files in the list and reporting every transition (such as `LF -> CRLF`) in viewer badges/notes and in the JSON `eol_changes` field.
- Pass `--exact-eol` to keep byte-exact CRLF/LF hunks (starts Pierre Diffs with the **Ignore line endings** toggle off).
- `--patch-file` always writes a byte-exact Git patch and does not accept `--exact-eol`.

### Git patch export (`--patch-file`)

- Use when a patch is the intended output or the environment cannot provide a usable viewer or HTML report.
- Choose an accessible file outside both snapshots (fails if the target already exists unless `--overwrite` is passed).
- The script always writes a byte-exact Git patch and returns `generated`, the patch path, `files`, `additions`, `deletions` (plus `eol_changes` when line endings changed), or `no-changes` when the snapshots match.
- For binary files, the patch records a change marker.
- If the host supports file attachments, attach the patch; otherwise share its accessible path. If Git is missing, explain why patch export is unavailable and provide the snapshot paths.

### Markdown diff export (`--markdown-file`)

- Use when the client renders Markdown natively (such as an IDE preview or Markdown artifact) or cannot open an interactive viewer.
- Choose a file outside both snapshots (fails if the target already exists unless `--overwrite` is passed). The script returns `generated`, the `markdown` path, and `files`, `additions`, and `deletions` counts (plus `eol_changes` when present), or `no-changes` when the snapshots match.
- Each file appears in a summary table and its own section with a clean unified `diff` code block. Dynamic backtick fences prevent conflicts with Markdown diffs.
- Binary changes, empty additions or deletions, pure renames, file mode changes, and line-ending changes are noted clearly without empty code blocks.
- CRLF/LF noise is collapsed by default while keeping line-ending transitions visible; pass `--exact-eol` to preserve raw line-ending hunks.
- If Git is missing, explain why Markdown export is unavailable and provide the snapshot paths.

## Remote review and sharing

- For remote or mobile review, prefer Pierre Diffs, which packages the review in one offline HTML file.
- Attach the Pierre Diffs HTML report if the host supports attachments; otherwise provide an accessible report path.
- A `generated` status means the HTML is ready to share.
- If you cannot provide a report or verify an interactive comparison, explain the limitation and follow the export steps (`--patch-file` or `--markdown-file`).

## Process lifetime and child-reaping environments

After opening a viewer, use its guide to verify the paths and differences. Do not assume that a zero exit code or a `launched` status alone proves an interactive window stayed open.

In execution environments that terminate child processes when a command exits (such as a Windows Job Object with `KILL_ON_JOB_CLOSE` or a process-group/cgroup reaper), keep the viewer order in [SKILL.md](../SKILL.md#open-a-comparison) instead of skipping web viewers for a desktop app:

- **`pierre-diffs`**: Run it normally when a desktop browser is available so it writes the offline HTML report and asks the default browser to open it. Always include the returned `report` path in your reply in case a cold-started browser was terminated or handoff did not complete. Pass `--no-open` (optionally with `--output "<output path>/review.html"`) only when no browser is available, launching a browser is unwanted, or you only need a file to share.
- **`difit`, `beyond-compare`, or `vscode`**: Pass `--wait` inside a host background or daemon command so the host keeps the process alive until review ends. The script prints and flushes one JSON line as soon as the viewer starts, then blocks until it closes.
- **No usable viewer or native Markdown client**: Export a Markdown diff (`--markdown-file`) or Git patch (`--patch-file`).
