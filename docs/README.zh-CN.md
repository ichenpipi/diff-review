<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

在差异查看器里审阅拟议改动或已完成改动，也可以比较文件或目录的两个版本。

[English](../README.md) | 简体中文 | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#查看器与依赖)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#支持的语言)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` 会把改动整理为可核验的 `Before` 与 `After` 快照，在你习惯的查看器中打开（Pierre Diffs 离线 HTML 报告、difit 本地网页、Beyond Compare 或 VS Code），并在 Agent 应用改动前检查你是否在审阅期间手工修改了 `After`。

## 解决什么问题？

在聊天窗口里直接审阅跨文件改动，很容易漏看缩进与行尾空白变化、仅改大小写的重命名或误删内容。

- 拟议改动先放进临时 `Before` 和 `After` 快照，确认前不改动你的工作区文件。
- 展示差异前用 `review_after.py record` 记录 `After` 清单，应用前再用 `check` 核对；如果在查看器里顺手改了 `After`，Agent 会拿到增量补丁再决定如何合并。
- 可以生成单文件离线 HTML 报告（Pierre Diffs）供电脑和手机浏览器打开，也可以在本地启动 difit、Beyond Compare、VS Code，或在没有查看器时导出按文件分节的 Markdown 差异文档或标准 Git 补丁。

## 快速开始

在项目目录中运行以下命令。[Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) 需要 Node.js 22.20 或更新版本。

```sh
# 项目级安装
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# 全局安装
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

安装后，在新会话中发送下面这条请求：

> 用 diff-review 展示拟议改动，等我确认后再应用。

### 给 Agent 的安装指引

1. 确认目标项目和客户端。用户未指定范围时，使用项目级安装。
2. 目标位置已有安装时，先核对其内容和来源。在目标项目目录运行以下命令，将 `<客户端标识>` 换成实际标识（例如 `codex`）。用户要求用户级安装时，加上 `--global`。

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<客户端标识>" --yes
   ```

3. 需要手动安装时，按[手动安装](#手动安装)复制完整技能目录。
4. 核对安装路径，确认其中包含 `SKILL.md`、`LICENSE`、`scripts/`、`references/` 和 `assets/`。按[验证安装](#验证安装)在新会话中检查客户端能否加载和使用技能，再报告安装路径和验证结果。

### 手动安装

下载仓库源码，将解压后的文件放入客户端支持的 `diff-review` 技能目录。保持 `SKILL.md`、`LICENSE`、`scripts/`、`references/` 和 `assets/` 在同一目录中。本技能遵循 [Agent Skills 规范](https://agentskills.io/specification)。

| 客户端 | 项目级技能目录 |
| :--- | :--- |
| Codex、Cursor、Gemini CLI、OpenCode、GitHub Copilot CLI、Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| VS Code 中的 GitHub Copilot | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | Agent 工作区内的 `skills/diff-review/` |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

其他客户端和用户级安装路径请查阅对应文档：[客户端目录参考](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code 的技能位置](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### 验证安装

在目标客户端开启新会话，请 Agent 用 `diff-review` 比较两份内容不同的文件。确认客户端加载了技能，并显示指定文件及预期差异。

## 查看器与依赖

Python 脚本仅使用 Python 3.8 及以上版本的标准库，无需安装第三方 Python 包。按系统情况可用 `python3` 或 `py -3` 替代 `python`。

| 查看器或输出方式 | `--viewer` | 额外要求 |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.zh-CN.md) | `pierre-diffs` | Git、Node.js 22+ 与 npm。在浏览器中打开单文件离线 HTML 报告。 |
| [difit](../references/difit.zh-CN.md) | `difit` | Git、Node.js 22.12+、npm，以及能访问 `127.0.0.1` 的浏览器。 |
| [Beyond Compare](../references/beyond-compare.zh-CN.md) | `beyond-compare` | 已安装 Beyond Compare，且可访问桌面会话。 |
| [VS Code](../references/vscode.zh-CN.md) | `vscode` | 已安装 VS Code 1.96+ 且可访问桌面会话（Linux 请使用非 Snap 版）。 |
| [导出补丁](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git。 |
| [导出 Markdown 差异](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git。支持 `--title` 与 `--exact-eol`，输出按文件分节的统一差异。 |

如需提前安装网页查看器的 npm 依赖，在技能目录运行对应指南里的 `npm ci` 命令。运行时缺少依赖，Agent 会按指南安装后重试。桌面查看器和运行时均使用本机已有安装。在单次命令结束后会回收子进程树的执行环境中，可对 Pierre Diffs 传入 `--no-open`（可选 `--output`）仅生成离线 HTML，对 `difit`、Beyond Compare 或 VS Code 传入 `--wait` 配合宿主后台任务保活，或直接导出 Markdown 差异与补丁。

## 支持的语言

文档与 Pierre Diffs 离线 HTML 报告均支持 10 种语言：

`en`（默认）、`zh-CN`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt`、`ru`

生成 Pierre Diffs 报告时可通过 `--language <代码>` 指定初始语言，也可以在报告的显示设置菜单里随时切换。`zh`、`zh-HK`、`zh-Hant`、`ja-JP`、`ko-KR`、`pt-BR`、`en-GB` 等常见缩写和地区标签会自动识别。

## 分享审阅结果

需要发给别人离线或手机端审阅时，可以请求生成 Pierre Diffs HTML 报告：

> 用 diff-review 比较 `before.txt` 和 `after.txt`，生成离线 HTML 报告。

分享 HTML 前，先核对报告里包含的内容：

- 默认从打包后体积最小的文件开始附带全文（全文增量上限 1 MiB，报告总预算 4 MiB）。加 `--diff-only` 可只保留差异及常规上下文，加 `--include-full-files` 可附带所有变更文本文件的全文。
- 传入 `--no-open` 可仅生成离线 HTML 而不打开浏览器；传入 `--output "review.html"` 可写入两份快照之外的指定文件（默认不覆盖已有文件，传入 `--overwrite` 可替换已有普通文件）。
- 传入 `--original-path` 会启用复制原项目绝对路径功能，同时也会把该本机路径写入 HTML。
- 文件存在 CRLF 与 LF 行尾变化时，Pierre Diffs、difit 与 Markdown 导出默认折叠行尾噪音，并在文件头徽标、侧栏统计与 JSON 输出（`eol_changes`）中标明行尾转换；Pierre Diffs 显示设置提供“忽略行尾差异”开关可切回逐字节差异，命令行也可传入 `--exact-eol`；`--patch-file` 始终输出逐字节精确补丁。
- 完整交互功能和体积限制见 [Pierre Diffs 指南](../references/pierre-diffs.zh-CN.md)。

如需导出标准 Git 补丁或按文件分节的 Markdown 差异，可写入两份快照之外的文件（默认不覆盖已有文件，传入 `--overwrite` 可替换已有普通文件）：

```sh
python -B "<技能目录>/scripts/open_review.py" "<Before 路径>" "<After 路径>" --patch-file "review.patch"
python -B "<技能目录>/scripts/open_review.py" "<Before 路径>" "<After 路径>" --markdown-file "review.md" --title "Review"
```

脚本以 JSON 返回输出文件路径、变更文件数与增删行统计（存在行尾变化时一并返回 `eol_changes`）。完整 Agent 审阅流程见 [SKILL.md](../SKILL.md)。

## 仓库目录结构

```text
diff-review/
├── SKILL.md                    # Agent 技能主指令
├── README.md                   # 英文主文档
├── docs/                       # 多语言 README（9 种语言）
├── references/                 # 各查看器使用指南（英文、简体中文）及参数与模式参考
├── scripts/                    # Python 3.8+ 启动、快照检查、补丁与 Markdown 导出脚本
├── tests/                      # Python、文档链接与 Pierre Diffs 自动化测试
└── assets/
    ├── logo.svg / logo.png     # 技能图标资源
    ├── pierre-diffs/           # 离线 HTML 报告模板、前端界面、多语言与许可声明
    ├── difit/                  # difit npm 清单与锁文件
    └── vscode-review/          # 临时 VS Code Diff/Changes 扩展
```

## 运行测试

```sh
python -B -m unittest discover -s tests -v
```

如需同时运行 Pierre Diffs 的 Node.js 渲染与多语言测试，先执行 `npm ci --ignore-scripts --prefix assets/pierre-diffs`。

## 许可证

项目原创代码和文档采用 [MIT 许可证](../LICENSE)。第三方组件继续遵循各自许可证。

## 第三方许可

Pierre Diffs 查看器包含 [Pierre 资源](../assets/pierre-diffs/LICENSE-pierre.txt) 和 [Geist 字体](../assets/pierre-diffs/LICENSE-geist.txt)。第三方许可声明与 MPL 语法源码见[内嵌依赖来源](../assets/pierre-diffs/licenses/README.md)。分享 HTML 报告时，请另附适用的许可声明，并说明如何获取对应的 MPL 语法源码。
