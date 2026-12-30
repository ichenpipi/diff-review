<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

変更案や変更済みファイルを差分ビューアで確認したり、ファイル・ディレクトリの 2 つのバージョンを比較したりできる Agent スキルです。

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語 | [한국어](README.ko.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#ビューアと動作要件)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#対応言語)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review` は検証可能な `Before` / `After` スナップショットを作成し、好みのビューア（Pierre Diffs のオフライン HTML、difit ローカル Web UI、Beyond Compare、VS Code）で開きます。承認後に適用する前に、レビュー中に `After` へ手動編集が入っていないかも確認します。

## 解決する課題

チャット画面で複数ファイルの変更を確認すると、空白文字の差分、大文字・小文字のみのリネーム、意図しない削除を見落としやすくなります。

- 提案中の変更を一時的な `Before` / `After` スナップショットにまとめるため、承認前に対象の作業ツリーを変更しません。
- 表示前に `review_after.py record` で `After` のマニフェストを記録し、適用前に `check` で照合します。ビューア上で `After` を手動修正した場合は差分パッチを返します。
- PC やスマートフォンのブラウザでオフライン表示できる単一 HTML レポート（Pierre Diffs）、ローカルの difit・Beyond Compare・VS Code、またはビューアが使えない環境向けのファイル別 Markdown 差分や標準 Git パッチ出力に対応します。

## クイックスタート

プロジェクトディレクトリで次のコマンドを実行します。[Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill) には Node.js 22.20 以降が必要です。

```sh
# プロジェクト単位でインストール
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# グローバルにインストール
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

インストール後、新しいセッションで試してみてください。

> diff-review で変更案を表示してください。承認するまで適用しないでください。

### エージェント向けインストール手順

1. 対象プロジェクトとクライアントを確認します。指定がなければプロジェクト単位でインストールします。
2. インストール先に既存コピーがある場合は内容と出典を先に確認します。対象プロジェクトで以下を実行し、`<client-id>` を実際のクライアント ID（例: `codex`）に置き換えます。ユーザー単位の場合は `--global` を付けます。

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. 手動導入する場合は[手動インストール](#手動インストール)に従ってスキルディレクトリ一式をコピーします。
4. 配置先に `SKILL.md`、`LICENSE`、`scripts/`、`references/`、`assets/` が揃っていることを確認し、新しいセッションで[インストールの確認](#インストールの確認)を行って結果を報告します。

### 手動インストール

リポジトリを取得し、展開したファイルをクライアント対応の `diff-review` スキルディレクトリにコピーします。`SKILL.md`、`LICENSE`、`scripts/`、`references/`、`assets/` をまとめて配置してください。本スキルは [Agent Skills 仕様](https://agentskills.io/specification) に準拠しています。

| クライアント | プロジェクト単位のスキルディレクトリ |
| :--- | :--- |
| Codex、Cursor、Gemini CLI、OpenCode、GitHub Copilot CLI、Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| VS Code の GitHub Copilot | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | エージェントワークスペース内の `skills/diff-review/` |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

その他のクライアントやグローバル配置先は公式ドキュメントを参照してください：[クライアント別ディレクトリ一覧](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code のスキル配置先](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### インストールの確認

対象クライアントで新しいセッションを開き、`diff-review` を使って内容の異なる 2 つのファイルを比較するよう依頼します。スキルが読み込まれ、期待どおりの差分が表示されることを確認してください。

## ビューアと動作要件

Python スクリプトは Python 3.8 以降の標準ライブラリのみで動作します。環境に応じて `python` を `python3` または `py -3` に置き換えてください。

| ビューア / 出力 | `--viewer` | 追加要件 |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git、Node.js 22 以降、npm。単一ファイルのオフライン HTML をブラウザで開きます。 |
| [difit](../references/difit.md) | `difit` | Git、Node.js 22.12 以降、npm、`127.0.0.1` に接続できるブラウザ。 |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | Beyond Compare 本体とデスクトップセッション。 |
| [VS Code](../references/vscode.md) | `vscode` | VS Code 1.96 以降とデスクトップセッション（Linux は非 Snap 版を使用）。 |
| [パッチ出力](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git。 |
| [Markdown 差分出力](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git。`--title` と `--exact-eol` に対応し、ファイル別の unified diff を出力します。 |

Web ビューアの npm パッケージを事前に導入する場合は、スキルディレクトリで各ガイドの `npm ci` コマンドを実行します。不足している場合は実行時にエージェントがガイドに従って導入し再試行します。デスクトップアプリやランタイムは既存のシステム環境を使用します。コマンド終了時に子プロセスツリーが回収される実行環境では、Pierre Diffs に `--no-open`（任意で `--output`）を指定してオフライン HTML のみ生成するか、`difit`・Beyond Compare・VS Code に `--wait` を指定してホストのバックグラウンドタスクで維持するか、Markdown 差分またはパッチを直接出力してください。

## 対応言語

ドキュメントと Pierre Diffs オフライン HTML レポートの両方が 10 言語に対応しています。

`en`（既定）、`zh-CN`、`zh-TW`、`ja`、`ko`、`es`、`fr`、`de`、`pt`、`ru`

Pierre Diffs レポート生成時に `--language <code>` で初期言語を指定できるほか、レポート内の表示設定メニューからいつでも切り替えられます。`zh`、`zh-HK`、`zh-Hant`、`ja-JP`、`ko-KR`、`pt-BR`、`en-GB` などの一般的な短縮形・地域タグは自動で正規化されます。

## レビューの共有

オフラインやスマートフォンでレビューしたい場合は、Pierre Diffs の HTML レポートを生成します。

> diff-review で `before.txt` と `after.txt` を比較し、オフライン HTML レポートを作成してください。

HTML を共有する前に、含まれる内容を確認してください。

- 既定では、圧縮後サイズの小さい変更ファイルから順に全文を埋め込みます（全文の追加上限 1 MiB、レポート合計予算 4 MiB）。差分と通常のコンテキストのみにする場合は `--diff-only`、すべての変更テキストファイル全文を含める場合は `--include-full-files` を指定します。
- ブラウザを開かずにオフライン HTML のみ生成する場合は `--no-open`、2 つのスナップショット外の指定ファイルへ書き出す場合は `--output "review.html"` を指定します（既定では既存ファイルを上書きせず、`--overwrite` を併用すると既存の通常ファイルを置き換えます）。
- `--original-path` を渡すと元の絶対パスをコピーできるようになりますが、そのローカルパスが HTML 内に書き込まれます。
- ファイルに CRLF と LF の改行コード変化がある場合、Pierre Diffs・difit・Markdown 出力は既定で改行コードのみのノイズを折りたたみ、ファイル見出しのバッジ、サイドバー統計、JSON 出力（`eol_changes`）で変換内容を示します。Pierre Diffs の表示設定にある「改行コードの差異を無視」スイッチや CLI の `--exact-eol` でバイト単位の改行差分へ切り替えられ、`--patch-file` は常にバイト単位の正確なパッチを出力します。
- 詳しい操作方法とサイズ上限は [Pierre Diffs ガイド](../references/pierre-diffs.md) を参照してください。

標準の Git パッチやファイル別 Markdown 差分が必要な場合は、2 つのスナップショット外のファイルへ出力します（既定では既存ファイルを上書きせず、`--overwrite` を併用すると既存の通常ファイルを置き換えます）。

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

スクリプトは出力ファイルのパス、変更ファイル数、増減行数を JSON で返します（改行コードの変化がある場合は `eol_changes` も返します）。エージェント向けの詳細な手順は [SKILL.md](../SKILL.md) を参照してください。

## リポジトリ構成

```text
diff-review/
├── SKILL.md                    # エージェント向けスキル手順書
├── README.md                   # 英語ドキュメント
├── docs/                       # 多言語 README（9 言語）
├── references/                 # ビューア別ガイド（EN、zh-CN）と引数・モードリファレンス
├── scripts/                    # Python 3.8+ 起動・スナップショット検証・パッチ・Markdown 出力スクリプト
├── tests/                      # Python・ドキュメント・Pierre Diffs 自動テスト
└── assets/
    ├── logo.svg / logo.png     # スキルアイコン
    ├── pierre-diffs/           # オフライン HTML テンプレート・UI・多言語データ・ライセンス
    ├── difit/                  # difit 用 npm マニフェストとロックファイル
    └── vscode-review/          # 一時的な VS Code Diff/Changes 拡張機能
```

## テストの実行

```sh
python -B -m unittest discover -s tests -v
```

Pierre Diffs の Node.js レンダリングテストも含める場合は、先に `npm ci --ignore-scripts --prefix assets/pierre-diffs` を実行してください。

## ライセンス

本プロジェクトのオリジナルコードおよびドキュメントは [MIT ライセンス](../LICENSE) で提供されます。サードパーティ製コンポーネントは各ライセンスに従います。

## サードパーティライセンス表記

Pierre Diffs ビューアには [Pierre アセット](../assets/pierre-diffs/LICENSE-pierre.txt) と [Geist フォント](../assets/pierre-diffs/LICENSE-geist.txt) が含まれます。サードパーティ表記と MPL ライセンスの文法ソースについては [同梱依存関係の出典](../assets/pierre-diffs/licenses/README.md) を参照してください。HTML レポートを共有する際は、該当するライセンス表記を別途添え、MPL 文法ソースの入手方法を受領者へ案内してください。
