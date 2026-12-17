# Beyond Compare

[English](beyond-compare.md)

从技能目录调用脚本，第一项为 `Before`，第二项为 `After`。两项都可以是文件，也可以都是目录。

```powershell
python -B "<技能目录>/scripts/open_review.py" "<Before 路径>" "<After 路径>" --viewer beyond-compare
```

对比目录时，脚本会展开子目录。打开后，在本次会话中按内容核验文件。

1. 进入 **会话（Session）> 会话设置（Session Settings）> 比较（Comparison）**。
2. 启用 **比较文件名大小写（Compare filename case）** 和 **比较内容（Compare contents）**，内容比较选择 **二进制比较（Binary comparison）**。
3. 关闭 **快速测试判定相同时跳过（Skip if quick tests indicate files are the same）** 和 **覆盖快速测试结果（Override quick test results）**。关闭时间戳比较，避免将快照生成时间的差异计入改动。将设置仅应用于当前会话。
4. 确认文件过滤器包含本次涉及的所有相对路径。等待比较完成后，核对新增、删除、内容改动及仅改大小写的文件。仅改大小写时，核对同一行左右两侧的实际拼写。

对比文件时，Beyond Compare 会打开对应的文件比较视图。文本比较默认忽略 CRLF 与 LF 等行结束符差异。

脚本从 PATH 和 Windows 常见安装位置查找程序。自定义安装可通过 `--executable "<可执行文件路径>"` 指定。macOS 或 Linux 使用 PATH 里的 `bcompare`。

不同任务各用一个窗口。传入 `--wait` 时，脚本会自动附加独立实例参数（Windows 为 `/solo`，macOS 与 Linux 为 `-solo`），先输出并刷新就绪 JSON（包含 `"waiting": true`），再在前台阻塞等待该审阅窗口关闭。手动启动新任务也可在 Windows 上使用 `BCompare.exe /solo "<Before>" "<After>"`（目录对比可加 `/expandall`）。若比较已打开在其他任务的窗口中，可右键该标签页，选择 **Move Tab to New Window**。

程序可能把请求交给已运行的实例。默认省略 `--wait` 时，脚本不会附加 `/solo`，并会短暂等待单实例转交及启动检查完成。在单次命令结束后会回收子进程树的执行环境中，冷启动需要配合宿主的后台或守护命令机制使用 `--wait`；若不方便保持后台任务，则须在桌面预先手动保持一个 Beyond Compare 常驻实例并省略 `--wait`（且不要加 `/solo`）。在 Windows 上可查询 `Get-Process -Name BCompare` 的主窗口标题来定位窗口。启动进程 ID 和窗口标题只能辅助定位，核对左右路径及变更文件后再确认审阅已显示。

更新快照后，切回原标签页。目录比较使用 **刷新（Refresh）**，文本比较使用 **重新加载文件（Reload Files）**。核对更新后的差异。只有确认原视图已关闭或无法加载新版时，才按全局规则重新打开。

## 官方文档

- [官方命令行说明](https://www.scootersoftware.com/v5help/command_line_reference.html)
- [目录比较设置](https://www.scootersoftware.com/v5help/sessiondircomparison.html)
- [目录比较命令](https://www.scootersoftware.com/v5help/commandsdir.html)
- [文本比较命令](https://www.scootersoftware.com/v5help/commandstext.html)
