# Beyond Compare

[简体中文](beyond-compare.zh-CN.md)

Pass `Before` first and `After` second. Use two files or two directories.

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --viewer beyond-compare
```

For a directory comparison, the script expands subfolders. Verify the contents using these settings for the current session.

1. Open **Session > Session Settings > Comparison**.
2. Enable **Compare filename case** and **Compare contents**. Select **Binary comparison** as the content comparison method.
3. Disable **Skip if quick tests indicate files are the same** and **Override quick test results**. Turn off timestamp comparison so the snapshot creation times do not count as changes. Apply the settings to this session only.
4. Check that the file filter includes all relative paths in scope. Wait for the comparison to finish. Check added, deleted, and modified files, including case-only renames. For a case-only rename, check the spelling on both sides of the same row.

For a file comparison, Beyond Compare opens the corresponding file comparison view. The text view ignores line-ending differences such as CRLF versus LF by default.

The script checks PATH and common Windows installation locations. Use `--executable "<executable path>"` for a custom installation. On macOS or Linux, make `bcompare` available on PATH.

Use a separate window for each review task. Pass `--wait` to add the standalone flag automatically (`/solo` on Windows, `-solo` on macOS and Linux), print and flush the launch JSON (including `"waiting": true`), and block in the foreground until that review window closes. When launching manually on Windows, you can also run `BCompare.exe /solo "<Before>" "<After>"` (adding `/expandall` for directories). If the comparison opens in another task's window, right-click its tab and choose **Move Tab to New Window**.

Beyond Compare can hand the request to an existing instance. When `--wait` is omitted, the script does not pass `/solo` and briefly waits for single-instance handoff and startup checks. In execution environments that terminate child processes when a command exits, pair `--wait` with a host background or daemon command for cold starts; otherwise keep an external Beyond Compare window open beforehand and omit `--wait` (and `/solo`). On Windows, use `Get-Process -Name BCompare` to find a window by title. Confirm the paths and changed files in that window before reporting that the review is open.

When the snapshots change, return to the original tab. Use **Refresh** for directories or **Reload Files** for files. Verify the updated differences. Reopen the same comparison if the view is closed or cannot load the update.

## Official documentation

- [Command line reference](https://www.scootersoftware.com/v5help/command_line_reference.html)
- [Folder comparison settings](https://www.scootersoftware.com/v5help/sessiondircomparison.html)
- [Folder commands](https://www.scootersoftware.com/v5help/commandsdir.html)
- [Text Compare commands](https://www.scootersoftware.com/v5help/commandstext.html)
