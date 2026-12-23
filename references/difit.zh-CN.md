# difit

[English](difit.md)

首次使用时，在技能目录安装 difit。需要 Git、npm 和 Node.js 22.12 或更新版本。

```sh
npm ci --ignore-scripts --prefix assets/difit
```

```sh
python -B scripts/open_review.py "<Before 路径>" "<After 路径>" --viewer difit
```

difit 只监听本机 `127.0.0.1`，在默认浏览器中打开审阅页。可从文件树选择变更文件，也可复制逐行评语。关闭或刷新页面时，difit 会在浏览器连接断开后停止本次服务。

difit 使用启动时传入的补丁，默认折叠 CRLF 与 LF 行尾噪音（脚本 JSON 仍会通过 `eol_changes` 报告行尾变化，需要逐字节行尾差异时传入 `--exact-eol`）。提案改变后，从同一对快照生成新补丁并重新启动审阅。刷新旧页面会断开当前连接。

核对变更文件、改名前后的拼写及空白差异。脚本在短暂启动存活检查通过后输出 `launched`，若 `difit` 启动即异常退出会直接报错。看到预期页面后再确认审阅已打开。

在单次命令结束后会回收子进程树的执行环境中，默认启动后立刻退出的方式会导致本地服务被终止。传入 `--wait` 可让脚本先输出并刷新就绪 JSON（包含 `"waiting": true`），再保持前台阻塞直至页面关闭或进程中止，适合配合宿主的后台或守护命令机制保活服务。

[官方演示](https://yoshiko-pg.github.io/difit/) · [补丁输入说明](https://github.com/yoshiko-pg/difit#stdin)
