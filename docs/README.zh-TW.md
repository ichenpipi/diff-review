<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

在差異檢視器中審閱擬議或已完成的變更，也可以比較檔案或目錄的兩個版本。

[English](../README.md) | [简体中文](README.zh-CN.md) | 繁體中文 | [日本語](README.ja.md) | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#檢視器與環境需求)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#支援語言)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` 會準備可驗證的 `Before` 與 `After` 快照，以你慣用的檢視器開啟（Pierre Diffs 離線 HTML、difit 本機網頁、Beyond Compare 或 VS Code），並在 Agent 套用核准變更前偵測你是否在審閱期間手動修改了 `After`。

## 解決什麼問題？

在對話視窗裡直接審閱跨檔案變更，很容易忽略縮排與行尾空白變化、僅改大小寫的重新命名或誤刪內容。

- 擬議變更先放進暫存的 `Before` 與 `After` 快照，核准前不動到工作區檔案。
- 顯示差異前先用 `review_after.py record` 記錄 `After` 清單，套用前再執行 `check`；若你在檢視器中順手改了 `After`，Agent 會取得增量 patch 再決定如何整合。
- 可產生單檔離線 HTML 報告（Pierre Diffs）供電腦與手機瀏覽器開啟，也能啟動 difit、Beyond Compare、VS Code，或在沒有檢視器時匯出依檔案分節的 Markdown 差異文件或標準 Git patch。

## 快速開始

在專案目錄中執行以下指令。[Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) 需要 Node.js 22.20 或更新版本。

```sh
# 專案層級安裝
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# 全域安裝
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

安裝完成後，在新對話中試試這句指令：

> 使用 diff-review 顯示擬議變更，等我核准後再套用。

### 給 Agent 的安裝指引

1. 確認目標專案與用戶端。除非使用者另有指定，否則以專案層級安裝。
2. 若目標位置已有安裝，先檢查其內容與來源。在目標專案目錄執行以下指令，將 `<client-id>` 換成目標用戶端識別碼（例如 `codex`）。若需使用者層級安裝，加上 `--global`。

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. 如需手動安裝，依[手動安裝](#手動安裝)複製完整技能目錄。
4. 確認安裝路徑包含 `SKILL.md`、`LICENSE`、`scripts/`、`references/` 與 `assets/`。依[驗證安裝](#驗證安裝)在新對話中確認載入與使用正常，再回報安裝路徑與驗證結果。

### 手動安裝

下載倉庫原始碼，將解壓後的檔案放進用戶端支援的 `diff-review` 技能目錄，並保留 `SKILL.md`、`LICENSE`、`scripts/`、`references/` 與 `assets/` 在一起。本技能遵循 [Agent Skills 規範](https://agentskills.io/specification)。

| 用戶端 | 專案層級技能目錄 |
| :--- | :--- |
| Codex、Cursor、Gemini CLI、OpenCode、GitHub Copilot CLI、Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| VS Code 中的 GitHub Copilot | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | Agent 工作區內的 `skills/diff-review/` |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

其他用戶端與全域安裝路徑請參考對應文件：[用戶端目錄參考](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code 技能路徑](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### 驗證安裝

在目標用戶端開啟新對話，請 Agent 用 `diff-review` 比較兩份內容不同的檔案，確認用戶端已載入技能並正確呈現差異。

## 檢視器與環境需求

Python 腳本僅需 Python 3.8 或更新版本的標準函式庫，無需第三方 Python 套件。視系統環境可用 `python3` 或 `py -3` 取代 `python`。

| 檢視器或輸出方式 | `--viewer` | 額外需求 |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git、Node.js 22+ 與 npm。以瀏覽器開啟單檔離線 HTML 報告。 |
| [difit](../references/difit.md) | `difit` | Git、Node.js 22.12+、npm，以及可連線至 `127.0.0.1` 的瀏覽器。 |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | 已安裝 Beyond Compare 並具備桌面工作階段。 |
| [VS Code](../references/vscode.md) | `vscode` | 已安裝 VS Code 1.96+ 並具備桌面工作階段（Linux 請使用非 Snap 版本）。 |
| [匯出補丁](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git。 |
| [匯出 Markdown 差異](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git。支援 `--title` 與 `--exact-eol`，輸出依檔案分節的統一差異。 |

若想預先安裝網頁檢視器的 npm 套件，可在技能目錄執行對應指南中的 `npm ci` 指令；若執行時缺少套件，Agent 也會依指南安裝後重試。桌面檢視器與執行環境均沿用系統現有安裝。在單次指令結束後會回收子程序樹的執行環境中，可對 Pierre Diffs 傳入 `--no-open`（可選 `--output`）僅產生離線 HTML，對 `difit`、Beyond Compare 或 VS Code 傳入 `--wait` 搭配宿主背景任務保活，或直接匯出 Markdown 差異與補丁。

## 支援語言

文件與 Pierre Diffs 離線 HTML 報告皆支援 10 種語言：

`en`（預設）、`zh-CN`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt`、`ru`

產生 Pierre Diffs 報告時可傳入 `--language <代碼>` 指定初始語言，也能在報告的顯示設定選單中隨時切換。常見縮寫與地區標籤（如 `zh`、`zh-HK`、`zh-Hant`、`ja-JP`、`ko-KR`、`pt-BR`、`en-GB`）會自動識別。

## 分享審閱結果

需要離線或在手機上審閱時，請 Agent 產生 Pierre Diffs HTML 報告：

> 使用 diff-review 比較 `before.txt` 與 `after.txt`，產生離線 HTML 報告。

分享 HTML 前，先確認報告包含的內容：

- 預設從壓縮後體積最小的檔案開始內嵌全文（全文增量上限 1 MiB，報告總預算 4 MiB）。加上 `--diff-only` 可僅保留差異與一般上下文，加上 `--include-full-files` 則內嵌所有變更文字檔的全文。
- 傳入 `--no-open` 可僅產生離線 HTML 而不開啟瀏覽器；傳入 `--output "review.html"` 可寫入兩份快照之外的指定檔案（預設不覆蓋已有檔案，傳入 `--overwrite` 可取代已有一般檔案）。
- 傳入 `--original-path` 會啟用複製原始絕對路徑的功能，同時將該本機路徑寫入 HTML。
- 當檔案存在 CRLF 與 LF 行尾變化時，Pierre Diffs、difit 與 Markdown 匯出預設折疊行尾雜訊，並在檔案標題徽標、側欄統計與 JSON 輸出（`eol_changes`）中標明行尾轉換；Pierre Diffs 顯示設定提供「忽略行尾差異」開關可切回逐位元組差異，命令列也可傳入 `--exact-eol`；`--patch-file` 始終輸出逐位元組精確補丁。
- 完整控制項與全文上限請參閱 [Pierre Diffs 指南](../references/pierre-diffs.md)。

若需要標準 Git patch 或依檔案分節的 Markdown 差異，可輸出至兩份快照之外的檔案（預設不覆蓋已有檔案，傳入 `--overwrite` 可取代已有一般檔案）：

```sh
python -B "<技能目錄>/scripts/open_review.py" "<Before 路徑>" "<After 路徑>" --patch-file "review.patch"
python -B "<技能目錄>/scripts/open_review.py" "<Before 路徑>" "<After 路徑>" --markdown-file "review.md" --title "Review"
```

腳本會以 JSON 回傳輸出檔案路徑、變更檔案數與增刪行統計（存在行尾變化時一併回傳 `eol_changes`）。完整 Agent 審閱流程見 [SKILL.md](../SKILL.md)。

## 倉庫目錄結構

```text
diff-review/
├── SKILL.md                    # Agent 技能指令
├── README.md                   # 英文主文件
├── docs/                       # 多語言 README（9 種語言）
├── references/                 # 各檢視器指南（英文、簡體中文）以及參數與模式參考
├── scripts/                    # Python 3.8+ 啟動、快照檢查、補丁與 Markdown 匯出腳本
├── tests/                      # Python、文件連結與 Pierre Diffs 自動化測試
└── assets/
    ├── logo.svg / logo.png     # 技能圖示資源
    ├── pierre-diffs/           # 離線 HTML 報告範本、介面、語系與授權聲明
    ├── difit/                  # difit npm 清單與鎖定檔
    └── vscode-review/          # 暫存 VS Code Diff/Changes 擴充套件
```

## 執行測試

```sh
python -B -m unittest discover -s tests -v
```

若要同時執行 Pierre Diffs 的 Node.js 渲染與多語言測試，請先執行 `npm ci --ignore-scripts --prefix assets/pierre-diffs`。

## 授權條款

專案原創程式碼與文件採用 [MIT 授權條款](../LICENSE)。第三方元件維持其各自授權。

## 第三方授權聲明

Pierre Diffs 檢視器包含 [Pierre 資源](../assets/pierre-diffs/LICENSE-pierre.txt) 與 [Geist 字型](../assets/pierre-diffs/LICENSE-geist.txt)。第三方授權聲明與 MPL 語法原始碼見[內嵌相依套件來源](../assets/pierre-diffs/licenses/README.md)。分享 HTML 報告時，請一併提供適用授權聲明，並說明如何取得對應的 MPL 語法原始碼。
