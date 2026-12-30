# Pierre Diffs

[English](pierre-diffs.md)

在技能目录安装网页查看器依赖。更新后也执行该命令。需要 Git、npm 和 Node.js 22 或更新版本。

```sh
npm ci --ignore-scripts --prefix assets/pierre-diffs
```

```sh
python -B scripts/open_review.py "<Before 路径>" "<After 路径>" --viewer pierre-diffs --language zh-CN
```

需要仅生成离线 HTML 而不拉起浏览器时，传入 `--no-open`（直接返回 `generated`）。需要写入指定文件时，传入 `--output "<输出路径>/review.html"`（目标须位于两份快照之外，默认不覆盖已有文件；如需替换已有普通文件，同时传入 `--overwrite`）。

`--language` 支持 10 种语言：`en`（默认）、`zh-CN`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt`、`ru`，并自动识别 `zh`、`zh-HK`、`zh-Hant`、`ja-JP`、`pt-BR` 等常见缩写和地区标签。技能调用时按当前对话语言选择。可以在齿轮菜单中随时切换界面语言。

远程审阅时，请同时发送 HTML 文件和适用的第三方许可声明。HTML 文件内置查看器和补丁，可以在手机或电脑浏览器中离线打开。

离线报告以纯文本显示 Ada、Gnuplot、Nginx、Org、Racket、APL、DAX、Dream Maker 和 Tcl 文件。这些文件仍显示差异标记以及报告已包含的全文。

HCL、Terraform 等语法的[第三方许可声明和 MPL 语法源码](../assets/pierre-diffs/licenses/README.md)随技能提供。分享内嵌这些语法的报告时，请说明如何获取对应的源码文件。

默认从打包后体积最小的文件开始附带全文，全文增量最多为 1 MiB，报告总预算为 4 MiB。差异报告本身达到 4 MiB 时，报告仍保留全部差异及其常规上下文。用 `--include-full-files` 附带所有变更文本文件的全文，或用 `--diff-only` 只保留差异和常规上下文。

脚本会请求默认浏览器打开报告。左侧只显示变更文件。使用搜索图标查找文件，或用筛选图标按新增、修改、删除和改名过滤。按住 Alt 单击一个状态时，只显示该状态。筛选和搜索只影响文件树。选择文件可跳到右侧相应差异，滚动时保留当前文件标题。

- 桌面布局可左右拖动文件树右边线调整宽度。用 Tab 聚焦分隔线后，可按左右方向键微调。
- 使用顶部的布局图标切换并排和统一显示。
- 点击文件标题中的 **显示全文**，可展开已嵌入的全文，再次点击可回到差异。
- 点击文件标题前的箭头可折叠或展开该文件。顶部按钮可批量折叠或展开。
- 打开主题菜单选择自动、浅色或深色。浅色和深色的二级菜单可另选调色板。重置后使用 `pierre-light` 和 `pierre-dark`。
- 打开齿轮菜单调整背景、行号、字号、换行、变更标记、行内高亮和语言。报告包含行尾格式变化（如 `LF → CRLF`）时，文件头会显示对应徽标，左下角统计会显示 **行尾变更** 文件数，齿轮菜单中还会出现 **忽略行尾差异** 开关（默认开启，关闭可切回逐字节原始行尾差异；命令行传入 `--exact-eol` 时默认关闭）。
- 在差异区按住 Ctrl 并向上或向下滚动，可放大或缩小字号。在报告内按 Ctrl 加加号键或减号键也可逐档调整。加号可用等号键或数字小键盘的加号键。macOS 也支持用 Command 代替 Ctrl。
- 启动时提供 `--original-path` 后，点击文件名后的复制按钮可复制原项目的绝对路径。目录审阅按原目录拼接差异中的路径，改名使用新名称，删除使用原名称。报告包含指定的本机项目位置。
- 可拖选并复制代码正文，包括未改动的行。单击行号可选中一行，拖动行号或按住 Shift 单击可选择多行。
- 左下角统计变更文件数、新增行、删除行和统一视图中的差异行数。行数包括补丁上下文。点击标题可展开或收起统计。

手机端进入报告时先显示统一差异，可用顶部按钮切换布局。点击文件树图标打开底部文件面板。面板打开时统计默认收起，选择文件后关闭面板并跳到对应差异。

核对内容、改名前后的拼写及空白差异，并检查脚本 JSON 返回中的 `files`、`additions`、`deletions` 以及是否存在意外的 `eol_changes` 告警。脚本输出报告路径。返回 `generated` 时，可以分享 HTML 或手动打开。确认浏览器已显示预期报告后，再报告审阅已打开。

在单次命令结束后会回收子进程树的执行环境（如启用 `KILL_ON_JOB_CLOSE` 的 Windows Job Object，或按命令清理进程组、cgroup 的沙箱）中，只要桌面浏览器可用，仍可直接运行 `pierre-diffs` 打开报告，并在回复中一并附上脚本返回的 `report` 路径。冷启动浏览器或 URL 交接较慢时，返回 `launched` 并不保证标签页已保留，因此不要仅凭退出码 `0` 断言浏览器已打开，也不要因为 `pierre-diffs` 不支持 `--wait` 而跳过网页查看器直接改用桌面查看器。仅在无可用浏览器、不希望自动打开浏览器或只需生成分享文件时传入 `--no-open`。

提案变更后，用同一对快照路径重新生成新报告，或传入 `--output` 与 `--overwrite` 更新指定 HTML 文件，并在浏览器中打开或刷新查看。旧报告仍会显示生成时的补丁。

工具栏图标来自 Pierre Icons 0.9.0。菜单样式和配色规则改编自 [DiffsHub 开源实现](https://github.com/pierrecomputer/pierre/tree/e03a4b80b5df6fcb3b7666809d7840bd40e6083a/apps/diffshub)。保留 [Apache 2.0 许可](../assets/pierre-diffs/LICENSE-pierre.txt)。存在随附的 Geist 1.9.2 `.woff2` 字体文件时，报告会将其内嵌（见 [OFL 字体许可](../assets/pierre-diffs/LICENSE-geist.txt)），缺失时回退到系统字体。代码优先使用系统本地的 Berkeley Mono，其次使用 Geist Mono 或系统等宽字体。

[Pierre Diffs](https://diffs.com/docs) · [Pierre Trees](https://trees.software/docs)
