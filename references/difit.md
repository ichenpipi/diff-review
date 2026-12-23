# difit

[简体中文](difit.zh-CN.md)

Requires Git, npm, and Node.js 22.12 or later. To install missing dependencies, run this command from the skill directory.

```sh
npm ci --ignore-scripts --prefix assets/difit
```

```sh
python -B scripts/open_review.py "<Before path>" "<After path>" --viewer difit
```

difit listens on `127.0.0.1` and opens its review page in the default browser. Use the file tree to select a changed file and copy line comments as needed. Closing or reloading the page disconnects the browser and stops the service for that review.

difit uses the patch it received at startup and collapses CRLF/LF line-ending noise by default (the launcher JSON still reports line-ending transitions under `eol_changes`; pass `--exact-eol` to keep raw byte-exact line-ending hunks). When the proposal changes, regenerate the patch from the same two snapshot paths and reopen the review.

Verify the changed files, both spellings of renamed files, and whitespace changes. The script runs a brief startup check and reports `launched` once the difit process stays alive (exiting with an error if difit crashes immediately). Confirm the expected page in the browser before reporting that the review is open.

In execution environments that terminate child processes when a command exits, returning immediately terminates the local server. Pass `--wait` to print and flush the launch JSON (including `"waiting": true`), then keep the command running in the foreground until the page closes or the process is stopped, pairing with a host background or daemon command to keep the server alive.

[Official demo](https://yoshiko-pg.github.io/difit/) · [Patch input documentation](https://github.com/yoshiko-pg/difit#stdin)
