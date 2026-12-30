<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

Review proposed or completed changes in a diff viewer, or compare two versions of a file or directory.

English | [简体中文](docs/README.zh-CN.md) | [繁體中文](docs/README.zh-TW.md) | [日本語](docs/README.ja.md) | [한국어](docs/README.ko.md) | [Español](docs/README.es.md) | [Français](docs/README.fr.md) | [Deutsch](docs/README.de.md) | [Português](docs/README.pt.md) | [Русский](docs/README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#viewers-and-requirements)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#supported-languages)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

</div>

`diff-review` prepares verifiable `Before` and `After` snapshots, opens them in your chosen viewer (offline HTML via Pierre Diffs, local web UI via difit, Beyond Compare, or VS Code), and checks whether you edited `After` before the agent applies the approved changes.

## Why use it

Multi-file edits inside a chat window make it easy to miss whitespace changes, case-only renames, or accidental deletions.

- Proposed edits live in temporary `Before` and `After` snapshots, leaving your working tree untouched until you approve.
- `review_after.py` records a manifest of `After` before showing the diff and checks it again before applying changes, returning a patch if you edited `After` in the viewer.
- Reviews open as a single offline HTML file in desktop or mobile browsers (Pierre Diffs), in local desktop apps (`difit`, Beyond Compare, VS Code), or export as a per-file Markdown diff or standard Git patch when no viewer is available.

## Quick start

Run this command from your project directory. The [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) requires Node.js 22.20 or later.

```sh
# Project scope
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# Global scope
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

After installation, try this in a new session:

> Use diff-review to show me the proposed changes. Wait for my approval before applying them.

### Installation instructions for agents

1. Identify the target project and client. Install at project scope unless the user specifies another scope.
2. If the destination already has a copy, check its contents and source first. Run the following command from the target project, replacing `<client-id>` with the target client ID (such as `codex`). Add `--global` for a user-level installation.

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. For a manual installation, copy the complete skill directory using the [manual installation steps](#manual-installation).
4. Check the installed path and confirm it includes `SKILL.md`, `LICENSE`, `scripts/`, `references/`, and `assets/`. Follow [Verify your installation](#verify-your-installation) in a new session, then report the installed path and verification result.

### Manual installation

Download the repository source and copy the extracted files into a `diff-review` directory supported by your client. Keep `SKILL.md`, `LICENSE`, `scripts/`, `references/`, and `assets/` together. The skill follows the [Agent Skills specification](https://agentskills.io/specification).

| Client | Project skill directory |
| :--- | :--- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| GitHub Copilot in VS Code | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | `skills/diff-review/` in the agent workspace |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

For other clients and user-level installation paths, see your client's skill documentation: [Client directory reference](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code skill locations](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### Verify your installation

Open a new session in your client and ask it to use `diff-review` to compare two files with different contents. Confirm that the client loads the skill and shows the expected differences for the files you named.

## Viewers and requirements

The Python scripts require Python 3.8 or later with standard library modules only. Substitute `python3` or `py -3` where needed on your system.

| Viewer or output | `--viewer` | Additional requirements |
| :--- | :--- | :--- |
| [Pierre Diffs](references/pierre-diffs.md) | `pierre-diffs` | Git, Node.js 22+, and npm. Opens a single-file offline HTML report in your browser. |
| [difit](references/difit.md) | `difit` | Git, Node.js 22.12+, npm, and a browser that can reach `127.0.0.1`. |
| [Beyond Compare](references/beyond-compare.md) | `beyond-compare` | Installed Beyond Compare and a desktop session. |
| [VS Code](references/vscode.md) | `vscode` | Installed VS Code 1.96+ and a desktop session (use a non-Snap build on Linux). |
| [Patch export](SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git. |
| [Markdown diff export](SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git. Supports `--title` and `--exact-eol`, and outputs a per-file unified diff. |

To pre-install a web viewer's npm packages, run the `npm ci` command in its guide from the skill directory. If packages are missing at runtime, the agent follows the guide and retries the viewer. The scripts use the desktop viewers and runtimes already installed on your system. In execution environments that terminate child processes when a command exits, pass `--no-open` (optionally with `--output`) to generate an offline Pierre Diffs HTML report only, pass `--wait` with `difit`, Beyond Compare, or VS Code inside a host background task, or export a Markdown diff or Git patch directly.

## Supported languages

Both the documentation and the Pierre Diffs offline HTML report support 10 languages:

`en` (default), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`

Pass `--language <code>` when generating a Pierre Diffs report, or switch languages directly inside the report's display settings menu. Common aliases and regional tags (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `ko-KR`, `pt-BR`, `en-GB`, etc.) normalize automatically.

## Share a review

For offline or mobile review, ask for a Pierre Diffs HTML report:

> Use diff-review to compare `before.txt` and `after.txt` and generate an offline HTML report.

Before sharing the HTML file, check what it includes:

- By default, the report embeds full copies of the smallest changed files (up to 1 MiB of full-file context within a 4 MiB total budget). Pass `--diff-only` to include only the diff and its usual context, or `--include-full-files` to embed all changed text files.
- Pass `--no-open` to generate the offline HTML without launching a browser, and `--output "review.html"` to write it to a specific file outside both snapshots (refuses to overwrite an existing file by default; add `--overwrite` to replace an existing regular file).
- Passing `--original-path` enables copying original absolute paths, which writes that local path into the HTML file.
- When files change between CRLF and LF line endings, Pierre Diffs, difit, and Markdown exports collapse line-ending-only noise by default while reporting each transition in file-header badges, sidebar stats, and JSON output (`eol_changes`). Use the **Ignore line endings** toggle in Pierre Diffs settings or pass `--exact-eol` on the CLI to inspect byte-exact line-ending hunks; `--patch-file` always writes a byte-exact Git patch.
- See the [Pierre Diffs guide](references/pierre-diffs.md) for all controls and full-file limits.

To export a standard Git patch or a per-file Markdown diff instead, write it to a file outside both snapshots (refuses to overwrite an existing file by default; add `--overwrite` to replace an existing regular file):

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

The script returns the output file path, changed file count, and addition/deletion counts as JSON (plus `eol_changes` whenever line endings change). See [SKILL.md](SKILL.md) for the complete agent workflow.

## Repository layout

```text
diff-review/
├── SKILL.md                    # Agent skill instructions
├── README.md                   # English documentation
├── docs/                       # Localized READMEs (9 languages)
├── references/                 # Viewer guides (EN, zh-CN) and CLI arguments/modes reference
├── scripts/                    # Python 3.8+ launcher, snapshot, patch, and Markdown scripts
├── tests/                      # Automated Python, docs, and Pierre Diffs test suite
└── assets/
    ├── logo.svg / logo.png     # Skill icon assets
    ├── pierre-diffs/           # Offline HTML report template, UI, locales, and licenses
    ├── difit/                  # difit npm manifest and lockfile
    └── vscode-review/          # Temporary VS Code diff/changes extension
```

## Running tests

```sh
python -B -m unittest discover -s tests -v
```

To include the Pierre Diffs Node.js rendering tests, run `npm ci --ignore-scripts --prefix assets/pierre-diffs` first.

## License

The original project code and documentation are available under the [MIT License](LICENSE). Third-party components retain their own licenses.

## Third-party notices

The Pierre Diffs viewer includes [Pierre assets](assets/pierre-diffs/LICENSE-pierre.txt) and [Geist fonts](assets/pierre-diffs/LICENSE-geist.txt). See [bundled dependency sources](assets/pierre-diffs/licenses/README.md) for third-party notices and MPL-licensed grammar source files. When sharing an HTML report, provide the applicable notices separately and tell recipients how to obtain any corresponding MPL-licensed grammar sources.
