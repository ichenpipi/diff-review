<!-- markdownlint-disable-next-line MD041 -->
<div align="center">

<img src="../assets/logo.svg" alt="diff-review logo" width="88" height="88">

# diff-review

Diff 뷰어에서 제안된 변경 사항이나 완료된 변경 사항을 검토하고, 파일 또는 디렉터리의 두 버전을 비교할 수 있는 Agent 스킬입니다.

[English](../README.md) | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | [日本語](README.ja.md) | 한국어 | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt.md) | [Русский](README.ru.md)

[![Tests](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml/badge.svg)](https://github.com/ichenpipi/diff-review/actions/workflows/test.yml)
[![Python 3.8+](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![Viewers](https://img.shields.io/badge/viewers-4%20%2B%20patch%20%2B%20md-indigo.svg)](#뷰어-및-요구-사항)
[![Languages](https://img.shields.io/badge/languages-10-teal.svg)](#지원-언어)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](../LICENSE)

</div>

`diff-review`는 검증 가능한 `Before`와 `After` 스냅샷을 준비해 원하는 뷰어(Pierre Diffs 오프라인 HTML, difit 로컬 웹 UI, Beyond Compare, VS Code)로 열고, 에이전트가 승인된 변경을 적용하기 전에 `After`에 수동 수정이 있었는지 확인합니다.

## 왜 필요한가요?

채팅창 안에서 여러 파일의 변경 사항을 직접 확인하면 공백 변경, 대소문자만 바뀐 이름 변경, 의도치 않은 삭제를 놓치기 쉽습니다.

- 제안된 수정 사항을 임시 `Before` 및 `After` 스냅샷에 담아 두므로 승인 전까지 작업 트리를 건드리지 않습니다.
- 차이를 표시하기 전에 `review_after.py record`로 `After` 매니페스트를 기록하고 적용 전에 `check`로 다시 확인해, 뷰어에서 `After`를 수정했다면 그 패치를 반환합니다.
- 데스크톱과 모바일 브라우저에서 오프라인으로 열리는 단일 HTML 보고서(Pierre Diffs), 로컬 데스크톱 앱(`difit`, Beyond Compare, VS Code), 또는 뷰어가 없을 때 파일별 Markdown diff 및 표준 Git 패치 내보내기를 지원합니다.

## 빠른 시작

프로젝트 디렉터리에서 다음 명령을 실행하세요. [Agent Skills CLI](https://github.com/vercel-labs/skills#install-a-skill)는 Node.js 22.20 이상이 필요합니다.

```sh
# 프로젝트 단위 설치
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review

# 전역 설치
npx skills add https://github.com/ichenpipi/diff-review --skill diff-review -g
```

설치 후 새 세션에서 다음과 같이 요청해 보세요.

> diff-review로 제안된 변경 사항을 보여 주세요. 내가 승인하기 전에는 적용하지 마세요.

### 에이전트용 설치 지침

1. 대상 프로젝트와 클라이언트를 확인합니다. 별도 지정이 없으면 프로젝트 단위로 설치합니다.
2. 대상 경로에 기존 설치본이 있으면 내용과 출처를 먼저 확인합니다. 대상 프로젝트에서 아래 명령을 실행하고 `<client-id>`를 실제 클라이언트 ID(예: `codex`)로 바꿉니다. 사용자 단위 설치는 `--global`을 추가합니다.

   ```sh
   npx skills add https://github.com/ichenpipi/diff-review --skill diff-review --agent "<client-id>" --yes
   ```

3. 수동 설치가 필요하면 [수동 설치](#수동-설치)를 따라 스킬 디렉터리 전체를 복사합니다.
4. 설치 경로에 `SKILL.md`, `LICENSE`, `scripts/`, `references/`, `assets/`가 모두 있는지 확인한 뒤, 새 세션에서 [설치 확인](#설치-확인)을 수행하고 경로와 검증 결과를 보고합니다.

### 수동 설치

저장소 소스를 내려받아 압축을 푼 파일을 클라이언트가 지원하는 `diff-review` 스킬 디렉터리에 복사합니다. `SKILL.md`, `LICENSE`, `scripts/`, `references/`, `assets/`를 함께 유지하세요. 이 스킬은 [Agent Skills 사양](https://agentskills.io/specification)을 따릅니다.

| 클라이언트 | 프로젝트 스킬 디렉터리 |
| :--- | :--- |
| Codex, Cursor, Gemini CLI, OpenCode, GitHub Copilot CLI, Antigravity | `.agents/skills/diff-review/` |
| Claude Code | `.claude/skills/diff-review/` |
| VS Code의 GitHub Copilot | `.github/skills/diff-review/` |
| Cline | `.cline/skills/diff-review/` |
| Windsurf | `.windsurf/skills/diff-review/` |
| OpenClaw | 에이전트 워크스페이스 내 `skills/diff-review/` |
| Qwen Code | `.qwen/skills/diff-review/` |
| Trae | `.trae/skills/diff-review/` |

다른 클라이언트와 사용자 단위 경로는 공식 문서를 참고하세요: [클라이언트 디렉터리 안내](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) · [VS Code 스킬 경로](https://code.visualstudio.com/docs/agent-customization/agent-skills#skill-locations)

### 설치 확인

클라이언트에서 새 세션을 열고, 내용이 다른 두 파일을 `diff-review`로 비교해 달라고 요청하세요. 스킬이 로드되어 지정한 파일의 예상 차이가 표시되는지 확인합니다.

## 뷰어 및 요구 사항

Python 스크립트는 Python 3.8 이상 표준 라이브러리만 사용합니다. 시스템 환경에 따라 `python` 대신 `python3` 또는 `py -3`을 사용하세요.

| 뷰어 또는 출력 | `--viewer` | 추가 요구 사항 |
| :--- | :--- | :--- |
| [Pierre Diffs](../references/pierre-diffs.md) | `pierre-diffs` | Git, Node.js 22+, npm. 브라우저에서 단일 파일 오프라인 HTML 보고서를 엽니다. |
| [difit](../references/difit.md) | `difit` | Git, Node.js 22.12+, npm, `127.0.0.1`에 연결 가능한 브라우저. |
| [Beyond Compare](../references/beyond-compare.md) | `beyond-compare` | 설치된 Beyond Compare 및 데스크톱 세션. |
| [VS Code](../references/vscode.md) | `vscode` | 설치된 VS Code 1.96+ 및 데스크톱 세션(Linux에서는 비-Snap 빌드 사용). |
| [패치 내보내기](../SKILL.md#export-a-patch-without-a-viewer) | `--patch-file` | Git. |
| [Markdown diff 내보내기](../SKILL.md#export-a-markdown-diff-without-a-viewer) | `--markdown-file` | Git. `--title`과 `--exact-eol`을 지원하며 파일별 unified diff를 출력합니다. |

웹 뷰어의 npm 패키지를 미리 설치하려면 스킬 디렉터리에서 해당 가이드의 `npm ci` 명령을 실행하세요. 실행 시 패키지가 없으면 에이전트가 가이드에 따라 설치한 뒤 다시 시도합니다. 데스크톱 뷰어와 런타임은 시스템에 이미 설치된 항목을 사용합니다. 명령 종료 시 하위 프로세스 트리가 정리되는 실행 환경에서는 Pierre Diffs에 `--no-open`(선택적으로 `--output`)을 전달해 오프라인 HTML만 생성하거나, `difit`·Beyond Compare·VS Code에 `--wait`를 지정해 호스트 백그라운드 작업으로 유지하거나, Markdown diff 또는 패치를 직접 내보내세요.

## 지원 언어

문서와 Pierre Diffs 오프라인 HTML 보고서 모두 10개 언어를 지원합니다.

`en`(기본값), `zh-CN`, `zh-TW`, `ja`, `ko`, `es`, `fr`, `de`, `pt`, `ru`

Pierre Diffs 보고서를 생성할 때 `--language <code>`로 초기 언어를 지정할 수 있으며, 보고서의 표시 설정 메뉴에서도 언제든 전환할 수 있습니다. `zh`, `zh-HK`, `zh-Hant`, `ja-JP`, `ko-KR`, `pt-BR`, `en-GB` 같은 약어 및 지역 태그는 자동으로 정규화됩니다.

## 리뷰 공유

오프라인 또는 모바일 환경에서 검토하려면 Pierre Diffs HTML 보고서를 생성하세요.

> diff-review로 `before.txt`와 `after.txt`를 비교해 오프라인 HTML 보고서를 만들어 주세요.

HTML을 공유하기 전에 포함된 내용을 확인하세요.

- 기본적으로 압축 후 크기가 작은 변경 파일부터 전체 내용을 포함합니다(전체 파일 추가 한도 1 MiB, 보고서 총 예산 4 MiB). 차이와 기본 컨텍스트만 포함하려면 `--diff-only`, 모든 변경된 텍스트 파일의 전체 내용을 포함하려면 `--include-full-files`를 사용합니다.
- 브라우저를 열지 않고 오프라인 HTML만 생성하려면 `--no-open`을, 두 스냅샷 바깥의 지정 파일로 저장하려면 `--output "review.html"`을 전달하세요(기본적으로 기존 파일을 덮어쓰지 않으며, `--overwrite`를 함께 전달하면 기존 일반 파일을 교체합니다).
- `--original-path`를 전달하면 원본 절대 경로 복사 기능이 활성화되며 해당 로컬 경로가 HTML에 기록됩니다.
- 파일에 CRLF와 LF 줄 바꿈 변화가 있으면 Pierre Diffs, difit 및 Markdown 내보내기는 기본적으로 줄 바꿈만의 노이즈를 접고 파일 헤더 배지, 사이드바 통계, JSON 출력(`eol_changes`)에 줄 바꿈 전환을 표시합니다. Pierre Diffs 표시 설정의 **줄 바꿈 차이 무시** 스위치나 CLI의 `--exact-eol`로 바이트 단위 줄 바꿈 차이로 전환할 수 있으며, `--patch-file`은 항상 바이트 단위의 정확한 패치를 출력합니다.
- 모든 조작법과 용량 제한은 [Pierre Diffs 가이드](../references/pierre-diffs.md)를 참고하세요.

표준 Git 패치나 파일별 Markdown diff가 필요하면 두 스냅샷 바깥의 파일로 내보내세요(기본적으로 기존 파일을 덮어쓰지 않으며, `--overwrite`를 함께 전달하면 기존 일반 파일을 교체합니다).

```sh
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --patch-file "review.patch"
python -B "<skill directory>/scripts/open_review.py" "<Before path>" "<After path>" --markdown-file "review.md" --title "Review"
```

스크립트는 출력 파일 경로, 변경 파일 수, 추가·삭제 줄 수를 JSON으로 반환합니다(줄 바꿈 변화가 있으면 `eol_changes`도 함께 반환). 전체 에이전트 워크플로는 [SKILL.md](../SKILL.md)를 참고하세요.

## 저장소 구조

```text
diff-review/
├── SKILL.md                    # 에이전트 스킬 지침
├── README.md                   # 영문 문서
├── docs/                       # 다국어 README (9개 언어)
├── references/                 # 뷰어별 가이드 (EN, zh-CN) 및 인자·모드 참고 문서
├── scripts/                    # Python 3.8+ 실행·스냅샷 검증·패치·Markdown 내보내기 스크립트
├── tests/                      # Python·문서·Pierre Diffs 자동 테스트
└── assets/
    ├── logo.svg / logo.png     # 스킬 아이콘 에셋
    ├── pierre-diffs/           # 오프라인 HTML 템플릿·UI·다국어·라이선스
    ├── difit/                  # difit npm 매니페스트 및 락파일
    └── vscode-review/          # 임시 VS Code Diff/Changes 확장
```

## 테스트 실행

```sh
python -B -m unittest discover -s tests -v
```

Pierre Diffs의 Node.js 렌더링 테스트까지 함께 실행하려면 먼저 `npm ci --ignore-scripts --prefix assets/pierre-diffs`를 실행하세요.

## 라이선스

프로젝트 원본 코드와 문서는 [MIT 라이선스](../LICENSE)로 제공됩니다. 서드파티 구성 요소는 각자의 라이선스를 따릅니다.

## 서드파티 고지

Pierre Diffs 뷰어에는 [Pierre 에셋](../assets/pierre-diffs/LICENSE-pierre.txt)과 [Geist 폰트](../assets/pierre-diffs/LICENSE-geist.txt)가 포함되어 있습니다. 서드파티 고지와 MPL 라이선스 문법 소스는 [번들 의존성 출처](../assets/pierre-diffs/licenses/README.md)를 참고하세요. HTML 보고서를 공유할 때는 해당 고지를 별도로 제공하고, 수신자가 관련 MPL 문법 소스를 얻는 방법을 안내해야 합니다.
