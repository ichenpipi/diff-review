# Pierre Diffs

[简体中文](pierre-diffs.zh-CN.md)

Requires Git, npm, and Node.js 22 or later. Run this command from the skill directory when the dependencies are missing or after updating the skill.

```sh
npm ci --ignore-scripts --prefix assets/pierre-diffs
```

```sh
python -B scripts/open_review.py "<Before path>" "<After path>" --viewer pierre-diffs --language en
```

Pass `--no-open` to generate the offline HTML report without launching a browser (returns `generated` directly). Pass `--output "<output path>/review.html"` to write to a specific file outside both snapshots (refuses to overwrite an existing file by default; pair with `--overwrite` to replace an existing regular file).

Use `--language` to set the initial UI language. Supported values are `en` (default), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, and `ru`. Regional tags and common aliases (`zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `pt-BR`, etc.) normalize automatically. Choose the language that matches the conversation. You can switch languages at any time in the settings menu.

For remote review, send the HTML file with the applicable third-party notices. The HTML contains the viewer and patch and opens offline in a phone or desktop browser.

Offline reports display Ada, Gnuplot, Nginx, Org, Racket, APL, DAX, Dream Maker, and Tcl as plain text. The report keeps the diff markers and the available full-file context for these files.

The skill includes [third-party notices and MPL-licensed grammar sources](../assets/pierre-diffs/licenses/README.md) for grammars such as HCL and Terraform. If you share a report that embeds these grammars, tell recipients how to obtain the corresponding source files.

By default, the generator starts with the smallest packed files and adds up to 1 MiB of full-file context, within a 4 MiB total budget. If the report already reaches 4 MiB before adding full-file context, it keeps the entire diff with its usual context. Use `--include-full-files` to embed all changed text files in full or `--diff-only` to keep the diff and its usual context.

The script asks the default browser to open the report. The sidebar shows the changed files. Use search to find a file or filter by additions, modifications, deletions, and renames. Alt-click a status to show that status alone. Search and filters affect the file tree. Select a file to jump to its diff. The current file header stays visible while you scroll.

- On desktop, drag the right edge of the file tree to resize it. Use Tab to focus the divider and the arrow keys to adjust it.
- Use the layout control at the top to switch between split and unified views.
- Select **Show full file** on a file header to expand its embedded context. Select it again to return to the diff.
- Use the arrow next to a file heading to collapse or expand that file. Use the top controls to collapse or expand files together.
- The theme menu has automatic, light, and dark modes, with light and dark submenus for choosing palettes. Reset restores `pierre-light` and `pierre-dark`.
- Use settings to adjust the background, line numbers, font size, wrapping, change markers, inline highlighting, and language. When a report contains line-ending transitions (such as `LF → CRLF`), affected file headers display a transition badge, the lower-left summary adds a **Line endings** file count, and settings expose an **Ignore line endings** switch (enabled by default to focus on content changes; turn it off or pass `--exact-eol` to inspect raw byte-exact line-ending hunks).
- In the diff, hold Ctrl while scrolling or use Ctrl with plus or minus to zoom. You can use the plus key on the numeric keypad or the key that shares the equals sign. On macOS, you can also use Command.
- Pass `--original-path` to enable copying original absolute paths. For a directory review, the report joins each relative diff path to the supplied original directory. Renames use the new name and deletions use the original name. The report contains the supplied local path.
- Drag to select and copy code, including unchanged lines. Click a line number to select one line. Drag across line numbers or hold Shift and click to select a range.
- The lower-left summary shows changed files, additions, deletions, and unified diff lines including context. Click its heading to show or hide the counts.

On a phone, the report opens in unified view. Use the top control to switch layouts. Open the file tree from its icon. The file panel initially collapses the summary. Selecting a file closes the panel and jumps to that diff.

Verify the changes, including whitespace and both spellings of renamed files, and check `files`, `additions`, `deletions`, and any unexpected `eol_changes` in the script's JSON output. The script returns the report path. If it returns `generated`, the HTML is ready to share or open manually. Verify the report in a browser before reporting that it is open.

In execution environments that terminate child processes when a command exits (such as a Windows Job Object with `KILL_ON_JOB_CLOSE` or a process-group/cgroup reaper), still run `pierre-diffs` normally when a desktop browser is available, and always include the returned `report` path in your reply. Because a cold-started browser or a slow URL handoff may not survive command exit, a `launched` status or a zero exit code alone does not guarantee that the browser tab stayed open. Do not claim the tab is verified open from exit code `0` alone, and do not skip web viewers for a desktop viewer just because `pierre-diffs` does not support `--wait`. Pass `--no-open` only when no browser is available, launching a browser is unwanted, or you only need a file to share.

When the proposal changes, either generate a new report from the same two snapshot paths or pass `--output` with `--overwrite` to update a fixed HTML file, then open or reload it in the browser. The old report still shows the patch it was generated with.

The toolbar uses Pierre Icons 0.9.0. Menu styles and color rules are adapted from the [DiffsHub source](https://github.com/pierrecomputer/pierre/tree/e03a4b80b5df6fcb3b7666809d7840bd40e6083a/apps/diffshub) under the [Apache 2.0 license](../assets/pierre-diffs/LICENSE-pierre.txt). When the bundled Geist 1.9.2 `.woff2` fonts are present, the report embeds them under the [SIL Open Font License](../assets/pierre-diffs/LICENSE-geist.txt); otherwise it falls back to system fonts. Code uses local Berkeley Mono when available, then Geist Mono or the system monospace font.

[Pierre Diffs](https://diffs.com/docs) · [Pierre Trees](https://trees.software/docs)
